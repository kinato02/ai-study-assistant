# 🎓 AI Study Assistant

A Python-based personalized learning platform. Upload your study material
(PDF / DOCX / TXT) and it turns into a complete study companion: ask
questions with source citations, generate revision notes, exam questions,
MCQs and flashcards, take quizzes, track your weak topics, and get an
AI-generated study plan before your exam.

Runs **fully offline** — no API key, no internet connection, and no cost
required for any feature.

---

## 📑 Table of Contents

- [Features](#-features)
- [How the "AI" works](#-how-the-ai-works-no-api-key-required)
- [Run on Your PC (step-by-step)](#-run-on-your-pc-step-by-step)
- [Using the App](#-using-the-app)
- [Upload This Project to GitHub](#-upload-this-project-to-github)
- [Project Structure](#-project-structure)
- [Roadmap](#️-roadmap-documented-not-yet-implemented)

---

## ✨ Features

| Module | Status | Notes |
|---|---|---|
| Study Material Upload (PDF/DOCX/TXT) | ✅ Implemented | PyMuPDF with automatic `pypdf` fallback |
| AI Question Answering with source/page citation | ✅ Implemented | TF-IDF semantic retrieval (RAG-style), works fully offline; optional real LLM mode |
| Automatic Notes Generator | ✅ Implemented | Quick Revision / Short Notes / Detailed Notes |
| AI Question Generator | ✅ Implemented | Easy / Medium / Hard / Mixed, rule-based |
| Automatic MCQ Generator | ✅ Implemented | Keyword-blanking with topical distractors |
| Quiz Mode with scoring | ✅ Implemented | Records every attempt to SQLite |
| Flashcard Generator | ✅ Implemented | Definition-pattern + keyword extraction, flip UI |
| Weak Topic Detection | ✅ Implemented | Accuracy-by-topic from quiz history |
| Student Dashboard | ✅ Implemented | Plotly charts: accuracy by topic, attempts, streak |
| AI Study Planner | ✅ Implemented | Weighs weak topics ~2-3x more study time |
| Explain Like I'm a Beginner (5 levels) | ✅ Implemented | Beginner / School / College / Interview / Exam Answer |
| Voice Question Mode | 🔜 Not implemented | See Roadmap — needs a working mic and speech APIs |

---

## 🧠 How the "AI" works (no API key required)

```
Document → Text Extraction → Chunking → TF-IDF "Embeddings"
→ Cosine-Similarity Search → Relevant Context → Extractive Answer
```

Every feature works immediately after `pip install`, with zero API keys,
zero internet access, and zero cost. Optionally, you can paste an OpenAI
API key into the "Ask Questions" page for richer, LLM-generated answers —
if that call ever fails, it silently falls back to the offline mode so the
app never breaks.

---

## 💻 Run on Your PC (step-by-step)

### 1. Install Python
Check if you already have it:
```bash
python --version
```
Need Python 3.9+? Download it from [python.org/downloads](https://www.python.org/downloads/).
**On Windows**, tick "Add Python to PATH" during install.

### 2. Get the project onto your PC
Either download/unzip this project, or (once it's on GitHub — see below):
```bash
git clone https://github.com/YOUR-USERNAME/ai-study-assistant.git
cd ai-study-assistant
```

### 3. Open a terminal inside the project folder
- **Windows:** open the folder in File Explorer → click the address bar → type `cmd` → Enter
- **Mac:** right-click the folder → "New Terminal at Folder"
- **Linux:** right-click inside the folder → "Open Terminal Here"

### 4. Create a virtual environment
```bash
python -m venv venv
```

### 5. Activate it
```bash
# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```
Your terminal prompt should now start with `(venv)`.

### 6. Install dependencies
```bash
pip install -r requirements.txt
```

### 7. Run the app
```bash
streamlit run app.py
```
Your browser opens automatically at `http://localhost:8501`. If not, copy
that URL into your browser manually.

### 8. Stop the app
Go back to the terminal and press `Ctrl + C`.

**Next time**, you only need Steps 5 and 7 — activate the environment,
then run Streamlit.

---

## 🧪 Using the App

1. **📚 Materials** — upload a PDF/DOCX/TXT (or use the included sample in
   `sample_material/`), type a subject name, click Upload.
2. **💬 Ask Questions** — ask something about that document; get an answer
   plus the exact source page.
3. **📝 Notes Generator** — pick the document, choose Quick / Short /
   Detailed, generate.
4. **❓ Question Generator** — generate exam-style questions by difficulty.
5. **🔠 MCQ Quiz** — take an auto-generated quiz; your score is saved
   automatically.
6. **🃏 Flashcards** — flip through auto-generated revision cards.
7. **📊 Dashboard** — see your accuracy by topic and your weak topics.
8. **🗓️ Study Planner** — enter your exam date; weak topics automatically
   get more study hours than topics you already know well.
9. **🧠 Explain Modes** — get any concept explained at the level you need.

### Quick backend sanity check (no browser needed)
```bash
python tests/test_end_to_end.py
```
Runs the entire pipeline (upload → retrieval → Q&A → notes → questions →
MCQs → flashcards → quiz simulation → weak-topic detection → study
planning → explanations) and prints the result of every step.

---

## 📤 Upload This Project to GitHub

You have two options — pick whichever feels easier.

### Option A: Using Git commands (recommended)

This project already comes with git initialized and one commit made, so
pushing it to GitHub takes just two commands.

**1. Create a new, empty repository on GitHub**
   Go to [github.com/new](https://github.com/new) → name it (e.g.
   `ai-study-assistant`) → **do NOT** tick "Add a README", "Add .gitignore",
   or "Choose a license" (this project already has those) → click
   **Create repository**. Keep the page open — you'll need the URL shown.

**2. Open a terminal inside the project folder** (same as Step 3 above)

**3. Run these two commands:**
```bash
git remote add origin https://github.com/YOUR-USERNAME/ai-study-assistant.git
git push -u origin main
```
Replace `YOUR-USERNAME/ai-study-assistant` with the actual URL GitHub
showed you in Step 1. If asked to log in, use your GitHub username and a
[Personal Access Token](https://github.com/settings/tokens) as the
password (GitHub no longer accepts your regular password over the command
line).

> If you ever start from a fresh copy that has **no** `.git` folder (e.g.
> after a plain zip download that stripped it), run `git init`,
> `git add .`, and `git commit -m "Initial commit"` first, then do steps
> 1-3 above.

**4. Refresh your GitHub repo page** — all the files should now be there. ✅

### Option B: Drag-and-drop via the GitHub website (no git commands)

1. Go to [github.com/new](https://github.com/new), create a new empty
   repository as in Option A step 1, then click **Create repository**.
2. On the new repo's page, click **"uploading an existing file"**.
3. Drag the entire contents of the project folder (not the folder itself —
   select everything *inside* it) into the browser window.
4. Scroll down, add a commit message like "Initial commit", click
   **Commit changes**.

> ⚠️ Note: the `data/`, `venv/`, and any `.db`/`__pycache__` files should
> **not** be uploaded — they're excluded automatically if you use Option A
> (thanks to `.gitignore`), but with drag-and-drop you'll need to manually
> avoid selecting the `venv/` folder if you created one inside the project
> directory.

### Cloning it back down later
Once it's on GitHub, you (or anyone else) can get a fresh copy anytime with:
```bash
git clone https://github.com/YOUR-USERNAME/ai-study-assistant.git
```
then follow the "Run on Your PC" steps above starting from Step 3.

---

## 📁 Project Structure

```
ai_study_assistant/
├── app.py                      # Streamlit entry point (Home page)
├── requirements.txt
├── README.md
├── LICENSE
├── data/                       # SQLite database lives here (auto-created)
├── database/
│   └── db.py                   # SQLite schema + all CRUD functions
├── modules/
│   ├── pdf_processor.py        # PDF / DOCX / TXT extraction
│   ├── text_chunker.py         # Sentence splitting, chunking, keywords
│   ├── summarizer.py           # Notes Generator
│   ├── question_generator.py   # Exam question generator
│   ├── mcq_generator.py        # MCQ generator
│   ├── flashcards.py           # Flashcard generator
│   ├── study_planner.py        # Exam-date based scheduler
│   └── ui_utils.py             # Shared Streamlit widgets
├── ai/
│   ├── retrieval.py            # TF-IDF semantic search ("embeddings")
│   ├── chatbot.py               # Q&A (offline + optional LLM mode)
│   └── explain.py              # 5-level concept explanations
├── pages/                      # Streamlit multi-page UI
│   ├── 1_📚_Materials.py
│   ├── 2_💬_Ask_Questions.py
│   ├── 3_📝_Notes_Generator.py
│   ├── 4_❓_Question_Generator.py
│   ├── 5_🔠_MCQ_Quiz.py
│   ├── 6_🃏_Flashcards.py
│   ├── 7_📊_Dashboard.py
│   ├── 8_🗓️_Study_Planner.py
│   └── 9_🧠_Explain_Modes.py
├── sample_material/
│   └── Operating_System_Sample_Notes.txt   # try the app immediately
└── tests/
    └── test_end_to_end.py      # Backend integration test (no Streamlit needed)
```

---

## 🛣️ Roadmap (documented, not yet implemented)

- **Voice Question Mode** — speech-to-text input and text-to-speech
  answers; needs a real microphone and a speech recognition service.
- **Real neural embeddings** — `ai/retrieval.py` is written so a
  sentence-transformer or OpenAI embeddings model can be swapped in
  behind the same `Retriever` interface without touching any other file.
- **OCR for scanned PDFs** — currently only text-based PDFs are supported.
- **Multi-user login** — the current schema is single-user/local; adding
  a `users` table and a `user_id` foreign key everywhere would be the
  natural next step.

---

## 🛠️ Tech Stack

Python · Streamlit · Pandas · NumPy · scikit-learn (TF-IDF retrieval) ·
PyMuPDF / pypdf · python-docx · SQLite · Plotly · (optional) OpenAI API

## 📄 License

MIT — see [LICENSE](LICENSE). Free to use, modify, and submit as your own
project work.
