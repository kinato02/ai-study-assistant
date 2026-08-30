import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import datetime
import streamlit as st
import pandas as pd
from database import db
from modules.study_planner import build_plan, plan_to_json

st.set_page_config(page_title="Study Planner - AI Study Assistant", page_icon="🗓️", layout="wide")
db.init_db()

st.title("🗓️ AI Study Planner")
st.caption("Enter your exam date and subjects — weak topics from your quiz history automatically get more time.")

subjects_available = db.get_subjects()
default_subjects = subjects_available if subjects_available else []

col1, col2 = st.columns(2)
with col1:
    exam_date = st.date_input("Exam date", min_value=datetime.date.today() + datetime.timedelta(days=1))
with col2:
    hours_per_day = st.slider("Available study hours per day", 1.0, 8.0, 2.5, step=0.5)

subjects_input = st.multiselect(
    "Subjects to include",
    options=default_subjects if default_subjects else ["General"],
    default=default_subjects if default_subjects else ["General"],
)

if st.button("📅 Generate Study Plan", type="primary") and subjects_input:
    topic_perf = db.topic_performance()  # uses quiz history across all subjects
    plan = build_plan(exam_date.isoformat(), subjects_input, topic_perf, hours_per_day=hours_per_day)
    db.save_study_plan(exam_date.isoformat(), subjects_input, plan_to_json(plan))
    st.session_state["study_plan"] = plan

plan = st.session_state.get("study_plan")

if plan:
    st.divider()
    st.subheader(f"Your {plan['days_left']}-Day Study Plan")

    if not any(day["blocks"] for day in plan["schedule"]):
        st.info("No quiz history yet, so this is a general full-syllabus review schedule. "
                 "Take some quizzes first for a plan that targets your weak topics specifically.")

    for day in plan["schedule"]:
        with st.expander(f"📆 Day {day['day_number']} — {day['date']}", expanded=(day['day_number'] <= 2)):
            if not day["blocks"]:
                st.caption("Free / buffer day.")
                continue
            rows = []
            for b in day["blocks"]:
                icon = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}.get(b["priority"], "⚪")
                rows.append({
                    "Priority": f"{icon} {b['priority']}",
                    "Subject": b["subject"],
                    "Topic": b["topic"],
                    "Hours": b["hours"],
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.divider()
    st.caption(
        "🔴 High priority = weak topics (accuracy below 60%) | "
        "🟡 Medium = moderate (60-80%) | 🟢 Low = strong topics (80%+)"
    )
