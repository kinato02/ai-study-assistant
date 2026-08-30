"""
modules/study_planner.py
---------------------------
Implements Module 10 - "AI Study Planner".

Given an exam date and a list of subjects, builds a day-by-day
revision schedule. If quiz performance data is available (from
database/db.py -> topic_performance), weaker topics are given more
study slots than strong ones, exactly as described in the blueprint.
"""

import datetime
import json
from typing import List, Dict, Optional


def _days_until(exam_date: str) -> int:
    exam = datetime.date.fromisoformat(exam_date)
    today = datetime.date.today()
    return max(1, (exam - today).days)


def build_plan(exam_date: str, subjects: List[str],
               topic_perf: Optional[List[Dict]] = None,
               hours_per_day: float = 2.5) -> Dict:
    """
    Returns a dict:
      {
        "days_left": int,
        "hours_per_day": float,
        "schedule": [
            {"date": "YYYY-MM-DD", "day_number": int, "blocks": [
                {"subject": str, "topic": str, "hours": float, "priority": "High"/"Medium"/"Low"}
            ]}
        ]
      }

    Weak topics (accuracy < 60%) get roughly 2x the time allocation of
    strong topics (accuracy >= 80%); everything else is "Medium" priority.
    """
    days_left = _days_until(exam_date)
    topic_perf = topic_perf or []

    # Build a weighted topic list per subject.
    # If we have no quiz history yet, every subject gets one generic
    # "Full Syllabus Review" block with equal weight.
    subject_topics = {s: [] for s in subjects}
    for t in topic_perf:
        # We don't always know which subject a topic belongs to from
        # quiz history alone in this simplified schema, so topics are
        # matched into the plan generically across all subjects when
        # a direct subject match isn't available.
        subject_topics.setdefault("_general", []).append(t)

    weighted_blocks = []
    if topic_perf:
        for t in topic_perf:
            acc = t["accuracy"]
            if acc < 60:
                weight, priority = 3, "High"
            elif acc < 80:
                weight, priority = 2, "Medium"
            else:
                weight, priority = 1, "Low"
            weighted_blocks.append({"topic": t["topic"], "weight": weight, "priority": priority})
    else:
        for s in subjects:
            weighted_blocks.append({"topic": f"{s} - Full Syllabus Review", "weight": 1, "priority": "Medium"})

    total_weight = sum(b["weight"] for b in weighted_blocks) or 1
    total_hours = days_left * hours_per_day

    # Allocate total hours proportionally to weight, then spread across days.
    for b in weighted_blocks:
        b["total_hours"] = round(total_hours * b["weight"] / total_weight, 1)

    # Round-robin the topics across the available days so revision is spaced out
    # (spaced repetition) rather than front-loaded.
    schedule = []
    today = datetime.date.today()
    subj_cycle = subjects if subjects else ["General"]

    # Flatten each topic into daily chunks based on its total_hours budget
    remaining = {b["topic"]: b["total_hours"] for b in weighted_blocks}
    priority_map = {b["topic"]: b["priority"] for b in weighted_blocks}
    topics_cycle = list(remaining.keys())

    for day_num in range(1, days_left + 1):
        date_str = (today + datetime.timedelta(days=day_num - 1)).isoformat()
        day_hours_left = hours_per_day
        blocks = []

        # Revise the topic(s) with the most remaining hours first each day
        topics_cycle.sort(key=lambda t: -remaining[t])

        for topic in topics_cycle:
            if day_hours_left <= 0:
                break
            if remaining[topic] <= 0:
                continue
            allocated = round(min(1.0, remaining[topic], day_hours_left), 1)
            if allocated <= 0:
                continue
            subject_for_topic = subj_cycle[topics_cycle.index(topic) % len(subj_cycle)]
            blocks.append({
                "subject": subject_for_topic,
                "topic": topic,
                "hours": allocated,
                "priority": priority_map[topic],
            })
            remaining[topic] -= allocated
            day_hours_left -= allocated

        if not blocks and any(v > 0 for v in remaining.values()):
            # Safety net: if rounding left tiny leftovers, dump them on the last day
            for topic, hrs in remaining.items():
                if hrs > 0:
                    blocks.append({"subject": "Revision", "topic": topic, "hours": round(hrs, 1), "priority": "Low"})
                    remaining[topic] = 0

        schedule.append({"date": date_str, "day_number": day_num, "blocks": blocks})

    plan = {"days_left": days_left, "hours_per_day": hours_per_day, "schedule": schedule}
    return plan


def plan_to_json(plan: Dict) -> str:
    return json.dumps(plan, indent=2)
