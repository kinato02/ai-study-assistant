import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import plotly.express as px
import pandas as pd
from database import db

st.set_page_config(page_title="Dashboard - AI Study Assistant", page_icon="📊", layout="wide")
db.init_db()

st.title("📊 Student Dashboard")
st.caption("Your progress, strengths, and weak topics at a glance.")

subjects = db.get_subjects()
subject = st.selectbox("Subject filter", ["All"] + subjects) if subjects else "All"

attempts = db.get_quiz_attempts(subject)
streak = db.get_streak()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Questions Attempted", len(attempts))
correct = sum(a["is_correct"] for a in attempts)
accuracy = round(100 * correct / len(attempts), 1) if attempts else 0.0
col2.metric("Overall Accuracy", f"{accuracy}%")
col3.metric("Current Streak", f"{streak['current_streak']} day(s)")
col4.metric("Longest Streak", f"{streak['longest_streak']} day(s)")

st.divider()

perf = db.topic_performance(subject)

if not perf:
    st.info("No quiz attempts yet. Take a quiz on the **🔠 MCQ Quiz** page to see your performance here.")
else:
    df = pd.DataFrame(perf)

    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Accuracy by Topic")
        fig = px.bar(
            df, x="topic", y="accuracy", color="accuracy",
            color_continuous_scale=["#E74C3C", "#F1C40F", "#2ECC71"],
            range_color=[0, 100],
            labels={"accuracy": "Accuracy (%)", "topic": "Topic"},
        )
        fig.add_hline(y=60, line_dash="dash", line_color="gray", annotation_text="Weak-topic threshold")
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.subheader("Attempts by Topic")
        fig2 = px.pie(df, names="topic", values="attempts", hole=0.4)
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    st.subheader("📉 Weak Topics (accuracy below 60%)")
    weak = [p for p in perf if p["accuracy"] < 60]
    if weak:
        for w in weak:
            st.error(f"**{w['topic']}** — {w['accuracy']}% accuracy ({w['correct']}/{w['attempts']} correct)")
        st.warning(
            "👉 Head to the **🗓️ Study Planner** page — these topics will automatically "
            "get more revision time in your schedule."
        )
    else:
        st.success("No weak topics detected yet — keep up the good work! 🎉")

    st.divider()
    st.subheader("💪 Strong Topics (accuracy 80% and above)")
    strong = [p for p in perf if p["accuracy"] >= 80]
    if strong:
        for s in strong:
            st.success(f"**{s['topic']}** — {s['accuracy']}% accuracy ({s['correct']}/{s['attempts']} correct)")
    else:
        st.info("No strong topics yet — keep practicing!")

    st.divider()
    st.subheader("Full Attempt Log")
    log_df = pd.DataFrame(attempts)[["attempted_at", "subject", "topic", "question", "selected_answer", "correct_answer", "is_correct"]]
    log_df["attempted_at"] = log_df["attempted_at"].str[:16].str.replace("T", " ")
    log_df["is_correct"] = log_df["is_correct"].map({1: "✅", 0: "❌"})
    st.dataframe(log_df, use_container_width=True, hide_index=True)
