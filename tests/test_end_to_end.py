"""
tests/test_end_to_end.py
---------------------------
A dependency-light integration test that exercises every backend module
in the same order the Streamlit UI would call them:

    upload -> extract -> chunk -> store -> retrieve -> answer
    -> notes -> questions -> mcqs -> flashcards -> quiz attempts
    -> weak topics -> study plan

Run with:  python tests/test_end_to_end.py

This does NOT require Streamlit, PyMuPDF, or Plotly to be installed --
only the core data/NLP stack (pandas, numpy, scikit-learn, python-docx,
pypdf) -- so it can be used as a quick sanity check in any environment.
"""

import sys
import os
import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import db
from modules.pdf_processor import process_upload
from modules.text_chunker import chunk_pages
from ai.retrieval import Retriever
from ai.chatbot import ask_question
from modules.summarizer import generate_notes
from modules.question_generator import generate_questions
from modules.mcq_generator import generate_mcqs
from modules.flashcards import generate_flashcards
from modules.study_planner import build_plan
from ai.explain import explain_concept

SAMPLE_TEXT = """
Operating System Unit 1: Process Management

A process is defined as a program in execution. It requires resources such as
CPU time, memory, files, and I/O devices to complete its execution.

There are several types of scheduling algorithms such as FCFS, SJF, Round Robin,
and Priority Scheduling.

Round Robin scheduling gives each process a fixed time quantum in a cyclic order.
The main advantage of Round Robin is that it is fair and prevents starvation.
A major disadvantage of Round Robin is that a very small time quantum increases
context switching overhead.

Deadlock is a situation where a set of processes are blocked because each process
is holding a resource and waiting for another resource held by another process.
For example, process A holds resource 1 and waits for resource 2, while process B
holds resource 2 and waits for resource 1, resulting in a permanent block.

Virtual memory is a memory management technique that allows execution of processes
that are not completely loaded into memory. Thrashing happens when the system
spends more time swapping pages than executing processes.
"""


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def run():
    # Use a throwaway test database so we don't pollute real user data.
    db.DB_PATH = os.path.join(os.path.dirname(db.DB_PATH), "test_study_assistant.db")
    if os.path.exists(db.DB_PATH):
        os.remove(db.DB_PATH)
    db.init_db()

    section("1. Upload & Text Extraction")
    filename = "OS_Unit1.txt"
    full_text, page_chunks = process_upload(filename, SAMPLE_TEXT.encode("utf-8"))
    print(f"Extracted {len(full_text.split())} words from '{filename}'")
    assert len(full_text.split()) > 50

    material_id = db.add_material(filename, "Operating System", "txt", full_text)
    retrieval_chunks = chunk_pages(page_chunks, max_words=60, overlap=10)
    db.add_chunks(material_id, retrieval_chunks)
    print(f"Material stored with id={material_id}, {len(retrieval_chunks)} retrieval chunks created")
    assert len(retrieval_chunks) > 0

    section("2. AI Question Answering (offline retrieval)")
    chunks = db.get_chunks(material_id)
    q1 = "What is round robin scheduling?"
    result = ask_question(q1, chunks)
    print(f"Q: {q1}\nA: {result['answer']}\nSources: {result['sources']}")
    assert "round robin" in result["answer"].lower() or "robin" in result["answer"].lower()

    q2 = "What causes a deadlock?"
    result2 = ask_question(q2, chunks)
    print(f"\nQ: {q2}\nA: {result2['answer']}\nSources: {result2['sources']}")
    assert result2["sources"]

    section("3. Notes Generator")
    notes = generate_notes(full_text, style="Short Notes")
    print(f"Generated {len(notes['bullet_notes'])} bullet notes")
    for b in notes["bullet_notes"]:
        print(" -", b)
    assert len(notes["bullet_notes"]) > 0

    section("4. Question Generator")
    questions = generate_questions(full_text, difficulty="Mixed", num_questions=6)
    print(f"Generated {len(questions)} exam questions")
    for q in questions:
        print(f" [{q['difficulty']}] {q['question']}")
    assert len(questions) > 0

    section("5. MCQ Generator")
    mcqs = generate_mcqs(full_text, num_questions=5, topic="Process Management")
    print(f"Generated {len(mcqs)} MCQs")
    for m in mcqs:
        print(" Q:", m["question"])
        print("   Options:", m["options"], "| Correct:", m["correct_answer"])
        assert m["correct_answer"] in m["options"]
        assert len(set(m["options"])) == len(m["options"])  # no duplicate options
    assert len(mcqs) > 0

    section("6. Flashcards")
    cards = generate_flashcards(full_text, max_cards=8)
    print(f"Generated {len(cards)} flashcards")
    for front, back in cards:
        print(f" FRONT: {front}\n BACK:  {back}\n")
    assert len(cards) > 0
    db.add_flashcards(material_id, "Operating System", cards)
    assert len(db.get_flashcards(material_id)) == len(cards)

    section("7. Simulate Quiz Attempts -> Weak Topic Detection")
    simulated_results = [
        ("CPU Scheduling", True), ("CPU Scheduling", False), ("CPU Scheduling", False), ("CPU Scheduling", False),
        ("Deadlocks", False), ("Deadlocks", True), ("Deadlocks", False),
        ("Process Management", True), ("Process Management", True), ("Process Management", True),
    ]
    for topic, correct in simulated_results:
        db.record_quiz_attempt(
            subject="Operating System", topic=topic, question="sample question",
            options="A, B, C, D", correct_answer="A",
            selected_answer=("A" if correct else "B"), is_correct=correct, material_id=material_id,
        )

    perf = db.topic_performance("Operating System")
    print("Topic performance:", perf)
    weak = db.weak_topics("Operating System", threshold=60.0)
    print("Weak topics:", weak)
    assert any(w["topic"] == "CPU Scheduling" for w in weak)
    assert not any(w["topic"] == "Process Management" for w in weak)

    section("8. Study Planner (should prioritize weak topics)")
    exam_date = (datetime.date.today() + datetime.timedelta(days=4)).isoformat()
    plan = build_plan(exam_date, ["Operating System"], perf, hours_per_day=3)
    print(f"Days left: {plan['days_left']}")
    cpu_hours = sum(
        b["hours"] for day in plan["schedule"] for b in day["blocks"] if b["topic"] == "CPU Scheduling"
    )
    pm_hours = sum(
        b["hours"] for day in plan["schedule"] for b in day["blocks"] if b["topic"] == "Process Management"
    )
    print(f"Total hours allocated -> CPU Scheduling (weak): {cpu_hours}, Process Management (strong): {pm_hours}")
    assert cpu_hours > pm_hours, "Weak topic should receive more study hours than the strong topic"

    section("9. Explain Modes")
    for level in ["Beginner", "Exam Answer"]:
        exp = explain_concept("deadlock", chunks, level=level)
        print(f"--- {level} ---")
        print(exp["explanation"])
        print()
        assert "deadlock" in exp["explanation"].lower()

    section("ALL TESTS PASSED ✅")
    os.remove(db.DB_PATH)


if __name__ == "__main__":
    run()
