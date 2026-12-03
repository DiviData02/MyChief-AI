
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from database.db import (
    initialize_database,
    get_dashboard_counts,
    fetch_tasks,
    fetch_reminders
)

from agent.orchestrator import run_agent

from tools.productivity_tools import (
    get_productivity_insights,
    create_task,
    list_tasks,
    complete_task,
    create_reminder,
    complete_reminder,
    delete_reminder,
    get_upcoming_deadlines
)


# ==========================================
# 1. ENVIRONMENT CONFIGURATION
# ==========================================

load_dotenv()

TIMEZONE = ZoneInfo("Asia/Kolkata")

st.set_page_config(
    page_title="MyChief AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

initialize_database()

if not os.getenv("GEMINI_API_KEY"):
    st.error("Gemini API key not found. Please check your .env file.")
    st.stop()


# ==========================================
# 2. SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "agent_history" not in st.session_state:
    st.session_state.agent_history = []

if "active_page" not in st.session_state:
    st.session_state.active_page = "Dashboard"


# ==========================================
# 3. CUSTOM DARK THEME
# ==========================================

st.markdown("""
<style>

.stApp {
    background: #0B0D17;
    color: #F5F5FA;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1450px;
}

section[data-testid="stSidebar"] {
    background: #101321;
    border-right: 1px solid #25283B;
}

section[data-testid="stSidebar"] > div {
    padding-top: 2rem;
}

h1, h2, h3 {
    color: #F5F5FA !important;
}

.brand-title {
    font-size: 27px;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -1px;
}

.brand-icon {
    color: #A78BFA;
}

.page-subtitle {
    color: #9296AC;
    font-size: 15px;
    margin-top: -10px;
    margin-bottom: 28px;
}

.footer {
    color: #777D96;
    text-align: center;
    font-size: 13px;
    padding-top: 20px;
}

div[data-testid="stMetric"] {
    background: #15192A;
    border: 1px solid #292D45;
    padding: 20px;
    border-radius: 15px;
}

div[data-testid="stMetricLabel"] {
    color: #A5A9BE;
}

div[data-testid="stMetricValue"] {
    color: #FFFFFF;
    font-size: 30px;
    font-weight: 750;
}

.stButton > button {
    background: #7C3AED;
    color: white;
    border: 1px solid #8B5CF6;
    border-radius: 10px;
    padding: 9px 18px;
    font-weight: 600;
    transition: 0.2s ease;
}

.stButton > button:hover {
    background: #6D28D9;
    border-color: #A78BFA;
    color: white;
}

.stTextInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] {
    background: #15192A;
    color: white;
    border-color: #30344C;
}

div[data-testid="stDataFrame"] {
    border: 1px solid #292D45;
    border-radius: 12px;
    overflow: hidden;
}

div[data-testid="stChatMessage"] {
    background: #15192A;
    border: 1px solid #292D45;
    border-radius: 15px;
    padding: 14px;
    margin-bottom: 12px;
}

div[data-testid="stChatInput"] {
    border-color: #7C3AED;
}

div[data-testid="stAlert"] {
    background: #15192A;
    border: 1px solid #292D45;
    border-radius: 12px;
}

hr {
    border-color: #292D45;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 4. HELPER FUNCTIONS
# ==========================================

def get_priority_chart_data(insights):

    priorities = {
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    raw_breakdown = insights.get(
        "priority_breakdown", {}
    )

    if isinstance(raw_breakdown, dict):

        for priority in priorities:

            value = raw_breakdown.get(priority, 0)

            priorities[priority] = int(value or 0)

    period_stats = insights.get(
        "period_statistics", {}
    )

    fallback_keys = {
        "High": "high_priority_completed",
        "Medium": "medium_priority_completed",
        "Low": "low_priority_completed"
    }

    for priority, key in fallback_keys.items():

        if priorities[priority] == 0:

            priorities[priority] = int(
                period_stats.get(key, 0) or 0
            )

    return pd.DataFrame({
        "Priority": list(priorities.keys()),
        "Completed Tasks": list(priorities.values())
    }).set_index("Priority")


def display_task_table(tasks, compact=False):

    if not tasks:
        st.info("No tasks available.")
        return

    task_df = pd.DataFrame([
        dict(task) for task in tasks
    ])

    if compact:

        preferred_columns = [
            "title",
            "due_date",
            "priority",
            "status"
        ]

        available_columns = [
            col for col in preferred_columns
            if col in task_df.columns
        ]

        if available_columns:
            task_df = task_df[available_columns]

    st.dataframe(
        task_df,
        use_container_width=True,
        hide_index=True
    )


def display_deadline_section(title, tasks, icon):

    st.markdown(f"#### {icon} {title}")

    if not tasks:
        st.caption("Nothing to show here.")
        return

    deadline_df = pd.DataFrame([
        {
            "Task": task.get("title", ""),
            "Due Date": task.get("due_date", ""),
            "Priority": task.get("priority", ""),
            "Status": task.get("status", "")
        }
        for task in tasks
    ])

    st.dataframe(
        deadline_df,
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# 5. FETCH DASHBOARD DATA
# ==========================================

counts = get_dashboard_counts()

total_tasks = counts[0]
pending_tasks = counts[1]
completed_tasks = counts[2]
total_reminders = counts[3]

today = datetime.now(
    TIMEZONE
).strftime("%A, %d %B %Y")


# ==========================================
# 6. SIDEBAR NAVIGATION
# ==========================================

with st.sidebar:

    st.markdown(
        '<div class="brand-title">'
        '<span class="brand-icon">✦</span> MyChief AI'
        '</div>',
        unsafe_allow_html=True
    )

    st.caption("YOUR PERSONAL CHIEF OF STAFF")

    st.divider()

    st.markdown("### Workspace")

    selected_page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "AI Assistant",
            "My Tasks",
            "My Reminders"
        ],
        key="active_page",
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("### Your Productivity")

    st.metric("Total Tasks", total_tasks)
    st.metric("Pending Tasks", pending_tasks)
    st.metric("Completed Tasks", completed_tasks)
    st.metric("Reminders", total_reminders)

    st.divider()

    if st.button(
        "Clear Conversation",
        use_container_width=True
    ):

        st.session_state.messages = []
        st.session_state.agent_history = []

        st.rerun()

    st.markdown(
        '<div class="footer">'
        'MyChief AI · Built to help you do more.'
        '</div>',
        unsafe_allow_html=True
    )


# ==========================================
# 7. MAIN HEADER
# ==========================================

st.markdown(
    '<div class="brand-title">'
    '<span class="brand-icon">✦</span> MyChief AI'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    f'<div class="page-subtitle">'
    f'Your personal AI Chief of Staff · {today}'
    f'</div>',
    unsafe_allow_html=True
)


# ==========================================
# 8. DASHBOARD
# ==========================================

if selected_page == "Dashboard":

    st.title("Your Workspace")

    st.markdown(
        '<p class="page-subtitle">'
        'An overview of your tasks, progress and productivity.'
        '</p>',
        unsafe_allow_html=True
    )

    # --------------------------------------
    # KPI CARDS
    # --------------------------------------

    st.markdown("### Productivity Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Tasks", total_tasks)

    with col2:
        st.metric("Pending Tasks", pending_tasks)

    with col3:
        st.metric("Completed Tasks", completed_tasks)

    with col4:
        st.metric("Reminders", total_reminders)

    st.divider()

    # --------------------------------------
    # QUICK CREATE TASK
    # --------------------------------------

    st.markdown("### ＋ Quick Create Task")

    with st.container(border=True):

        with st.form("dashboard_quick_task_form"):

            quick_title = st.text_input(
                "Task Title",
                placeholder="What do you need to accomplish?"
            )

            quick_col1, quick_col2 = st.columns(2)

            with quick_col1:

                quick_priority = st.selectbox(
                    "Priority",
                    ["Low", "Medium", "High"],
                    index=1,
                    key="dashboard_task_priority"
                )

            with quick_col2:

                quick_has_deadline = st.checkbox(
                    "Set a deadline",
                    key="dashboard_has_deadline"
                )

                if quick_has_deadline:

                    quick_due_date = st.date_input(
                        "Due Date",
                        min_value=datetime.now(
                            TIMEZONE
                        ).date(),
                        key="dashboard_due_date"
                    )

                else:

                    quick_due_date = None

            quick_submit = st.form_submit_button(
                "＋ Create Task",
                use_container_width=True
            )

            if quick_submit:

                if not quick_title.strip():

                    st.error("Please enter a task title.")

                else:

                    quick_date_string = (
                        quick_due_date.isoformat()
                        if quick_due_date
                        else ""
                    )

                    result = create_task(
                        title=quick_title,
                        due_date=quick_date_string,
                        priority=quick_priority
                    )

                    if result.get("success"):

                        st.success(
                            f"Task '{quick_title}' created successfully!"
                        )

                        st.rerun()

                    else:

                        st.error(
                            result.get(
                                "error",
                                "Unable to create task."
                            )
                        )

    st.divider()

    # --------------------------------------
    # UPCOMING DEADLINES
    # --------------------------------------

    st.markdown("### Upcoming Deadlines")

    try:
        deadline_result = get_upcoming_deadlines(7)

        if deadline_result.get("success"):

            deadline_summary = deadline_result.get("summary", {})

            deadline_col1, deadline_col2, deadline_col3 = st.columns(3)

            with deadline_col1:
                st.metric(
                    "Overdue",
                    deadline_summary.get("overdue", 0)
                )

            with deadline_col2:
                st.metric(
                    "Due Today",
                    deadline_summary.get("due_today", 0)
                )

            with deadline_col3:
                st.metric(
                    "Next 7 Days",
                    deadline_summary.get("upcoming", 0)
                )

            deadline_left, deadline_right = st.columns(2)

            with deadline_left:
                display_deadline_section(
                    "Overdue Tasks",
                    deadline_result.get("overdue_tasks", []),
                    "🔴"
                )

                display_deadline_section(
                    "Due Today",
                    deadline_result.get("due_today_tasks", []),
                    "🟠"
                )

            with deadline_right:
                display_deadline_section(
                    "Due in the Next 7 Days",
                    deadline_result.get("upcoming_tasks", []),
                    "🟣"
                )

        else:
            st.warning(
                deadline_result.get(
                    "error",
                    "Unable to load upcoming deadlines."
                )
            )

    except Exception as error:
        st.error(f"Unable to load upcoming deadlines: {error}")

    st.divider()

    # --------------------------------------
    # SMART PRODUCTIVITY INSIGHTS
    # --------------------------------------

    st.markdown("### Smart Productivity Insights")

    period_options = {
        "This Week": "week",
        "This Month": "month",
        "All Time": "all"
    }

    selected_period = st.selectbox(
        "Analytics Period",
        options=list(period_options.keys()),
        index=0
    )

    period = period_options[selected_period]

    try:

        insights = get_productivity_insights(period)

        if insights.get("success"):

            overall = insights.get("overall", {})
            period_stats = insights.get(
                "period_statistics", {}
            )
            pending_analysis = insights.get(
                "pending_analysis", {}
            )
            daily_trend = insights.get(
                "daily_trend", []
            )

            # Completion rate

            completion_rate = float(
                overall.get("completion_rate", 0) or 0
            )

            display_rate = min(
                max(completion_rate, 0),
                100
            )

            st.markdown("#### Overall Completion Rate")

            rate_col1, rate_col2 = st.columns([3, 1])

            with rate_col1:

                st.progress(display_rate / 100)

            with rate_col2:

                st.metric(
                    "Completion",
                    f"{display_rate:.1f}%"
                )

            stat1, stat2, stat3 = st.columns(3)

            with stat1:

                st.metric(
                    "Total Tasks",
                    overall.get("total_tasks", total_tasks)
                )

            with stat2:

                st.metric(
                    "Completed",
                    overall.get("completed_tasks", completed_tasks)
                )

            with stat3:

                st.metric(
                    "Pending",
                    overall.get("pending_tasks", pending_tasks)
                )

            st.divider()

            # ----------------------------------
            # PRODUCTIVITY CHARTS
            # ----------------------------------

            chart1, chart2 = st.columns(2)

            with chart1:

                st.markdown("#### Task Completion Trend")

                if daily_trend:

                    trend_df = pd.DataFrame(daily_trend)

                    if (
                        "date" in trend_df.columns
                        and "completed" in trend_df.columns
                    ):

                        trend_df["date"] = pd.to_datetime(
                            trend_df["date"]
                        )

                        trend_df = trend_df.sort_values(
                            "date"
                        )

                        trend_df = trend_df.set_index("date")

                        st.bar_chart(
                            trend_df[["completed"]],
                            use_container_width=True
                        )

                    else:

                        st.info(
                            "Daily trend data is not in the expected format."
                        )

                else:

                    st.info(
                        "No completion history is available."
                    )

            with chart2:

                st.markdown("#### Completed Tasks by Priority")

                priority_df = get_priority_chart_data(
                    insights
                )

                if priority_df["Completed Tasks"].sum() > 0:

                    st.bar_chart(
                        priority_df,
                        use_container_width=True
                    )

                else:

                    st.info(
                        "No completed task data is available."
                    )

            st.divider()

            # ----------------------------------
            # PENDING TASK ANALYSIS
            # ----------------------------------

            st.markdown("#### Pending Task Analysis")

            pending_col1, pending_col2, pending_col3 = (
                st.columns(3)
            )

            with pending_col1:

                st.metric(
                    "Overdue Tasks",
                    pending_analysis.get("overdue_tasks", 0)
                )

            with pending_col2:

                st.metric(
                    "Due Today",
                    pending_analysis.get("due_today_tasks", 0)
                )

            with pending_col3:

                st.metric(
                    f"Completed {selected_period}",
                    period_stats.get("completed_tasks", 0)
                )

            st.caption(
                f"Period: {insights.get('start_date')} "
                f"to {insights.get('end_date')}"
            )

        else:

            st.warning(
                insights.get(
                    "error",
                    "Productivity insights could not be loaded."
                )
            )

    except Exception as error:

        st.error(
            f"Unable to load productivity analytics: {error}"
        )

    st.divider()

    # --------------------------------------
    # RECENT TASKS AND AI ASSISTANT
    # --------------------------------------

    left, right = st.columns([1.5, 1])

    with left:

        st.markdown("### Recent Tasks")

        tasks = fetch_tasks()

        if tasks:

            display_task_table(
                tasks,
                compact=True
            )

        else:

            st.info("Your task list is currently empty.")

    with right:

        st.markdown("### Your AI Assistant")

        st.write(
            "Let MyChief help you organize your day, "
            "manage priorities and understand your productivity."
        )

        if st.button(
            "Talk to MyChief ✦",
            use_container_width=True
        ):

            st.session_state.active_page = "AI Assistant"
            st.rerun()

        st.divider()

        st.markdown("#### Quick Suggestions")

        st.caption("Try asking MyChief:")

        st.markdown("""
        - Plan my day.
        - Show my pending tasks.
        - Analyse my productivity.
        - Create a high-priority task.
        """)


# ==========================================
# 9. AI ASSISTANT
# ==========================================

elif selected_page == "AI Assistant":

    st.title("AI Assistant")

    st.markdown(
        '<p class="page-subtitle">'
        'Your intelligent productivity partner. '
        'Tell MyChief what you need.'
        '</p>',
        unsafe_allow_html=True
    )

    if not st.session_state.messages:

        st.markdown("### What can I help you with today?")

        st.markdown("""
        - **Plan:** Organize my day.
        - **Manage:** Create, view or complete tasks.
        - **Remind:** Save important reminders.
        - **Analyse:** Understand my productivity trends.
        """)

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_input = st.chat_input(
        "Ask MyChief anything..."
    )

    if user_input:

        st.session_state.messages.append({
            "role": "user",
            "content": user_input
        })

        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):

            with st.spinner("MyChief is thinking..."):

                try:

                    result = run_agent(
                        user_input,
                        st.session_state.agent_history
                    )

                    answer = result["answer"]

                    st.session_state.agent_history = (
                        result["history"]
                    )

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                    st.markdown(answer)

                    if result.get("activity"):

                        with st.expander("View Agent Activity"):

                            for activity in result["activity"]:

                                st.write(
                                    f"Tool: {activity['tool']}"
                                )

                                st.json(activity["arguments"])

                                st.write("Result:")

                                st.json(activity["result"])

                except Exception as error:

                    st.error(
                        f"Something went wrong: {error}"
                    )

        st.rerun()


# ==========================================
# 10. INTERACTIVE MY TASKS
# ==========================================

elif selected_page == "My Tasks":

    st.title("My Tasks")

    st.markdown(
        '<p class="page-subtitle">'
        'Create, organize and track your tasks in one place.'
        '</p>',
        unsafe_allow_html=True
    )

    # --------------------------------------
    # CREATE TASK
    # --------------------------------------

    st.markdown("### Create a New Task")

    with st.container(border=True):

        with st.form("create_task_form"):

            task_title = st.text_input(
                "Task Title",
                placeholder="e.g. Complete project documentation"
            )

            col1, col2 = st.columns(2)

            with col1:

                task_priority = st.selectbox(
                    "Priority",
                    ["Low", "Medium", "High"],
                    index=1
                )

            with col2:

                has_deadline = st.checkbox(
                    "Set a deadline",
                    value=False
                )

                if has_deadline:

                    task_due_date = st.date_input(
                        "Due Date",
                        min_value=datetime.now(
                            TIMEZONE
                        ).date()
                    )

                else:

                    task_due_date = None

            submitted = st.form_submit_button(
                "＋ Create Task",
                use_container_width=True
            )

            if submitted:

                if not task_title.strip():

                    st.error("Please enter a task title.")

                else:

                    due_date_string = (
                        task_due_date.isoformat()
                        if task_due_date
                        else ""
                    )

                    result = create_task(
                        title=task_title,
                        due_date=due_date_string,
                        priority=task_priority
                    )

                    if result.get("success"):

                        st.success(
                            f"Task created successfully! "
                            f"Task ID: {result['task_id']}"
                        )

                        st.rerun()

                    else:

                        st.error(
                            result.get(
                                "error",
                                "Unable to create task."
                            )
                        )

    st.divider()

    # --------------------------------------
    # TASK FILTERS
    # --------------------------------------

    st.markdown("### Manage Your Tasks")

    filter_col1, filter_col2, filter_col3 = st.columns(3)

    with filter_col1:

        status_filter = st.selectbox(
            "Status",
            ["All", "Pending", "Completed"]
        )

    with filter_col2:

        priority_filter = st.selectbox(
            "Priority",
            ["All", "High", "Medium", "Low"]
        )

    with filter_col3:

        sort_option = st.selectbox(
            "Sort By",
            [
                "Due Date (Earliest First)",
                "Due Date (Latest First)",
                "Recently Added"
            ]
        )

    # --------------------------------------
    # FETCH AND FILTER TASKS
    # --------------------------------------

    result = list_tasks("all")

    if not result.get("success"):

        st.error("Unable to retrieve tasks.")

    else:

        tasks = result.get("tasks", [])

        if status_filter != "All":

            tasks = [
                task for task in tasks
                if task["status"] == status_filter
            ]

        if priority_filter != "All":

            tasks = [
                task for task in tasks
                if task["priority"] == priority_filter
            ]

        if sort_option == "Recently Added":

            tasks.sort(
                key=lambda task: task["id"],
                reverse=True
            )

        elif sort_option == "Due Date (Earliest First)":

            tasks.sort(
                key=lambda task: (
                    task.get("due_date") is None,
                    task.get("due_date") or "",
                    task["id"]
                )
            )

        else:

            tasks.sort(
                key=lambda task: (
                    task.get("due_date") is None,
                    task.get("due_date") or "",
                    task["id"]
                ),
                reverse=True
            )

        # ----------------------------------
        # TASK SUMMARY
        # ----------------------------------

        all_tasks = result.get("tasks", [])

        total_count = len(all_tasks)

        pending_count = sum(
            1 for task in all_tasks
            if task["status"] == "Pending"
        )

        completed_count = sum(
            1 for task in all_tasks
            if task["status"] == "Completed"
        )

        summary1, summary2, summary3 = st.columns(3)

        with summary1:
            st.metric("Total Tasks", total_count)

        with summary2:
            st.metric("Pending", pending_count)

        with summary3:
            st.metric("Completed", completed_count)

        st.divider()

        # ----------------------------------
        # DISPLAY TASK CARDS
        # ----------------------------------

        if not tasks:

            st.info(
                "No tasks match your selected filters."
            )

        else:

            st.markdown(
                f"### Showing {len(tasks)} Tasks"
            )

            for task in tasks:

                task_id = task["id"]
                task_status = task["status"]
                task_priority = task["priority"]

                with st.container(border=True):

                    task_col, action_col = st.columns([4, 1])

                    with task_col:

                        if task_status == "Completed":

                            st.markdown(
                                f"~~**{task['title']}**~~"
                            )

                        else:

                            st.markdown(
                                f"**{task['title']}**"
                            )

                        priority_colors = {
                            "High": "🔴",
                            "Medium": "🟡",
                            "Low": "🟢"
                        }

                        priority_icon = priority_colors.get(
                            task_priority,
                            "⚪"
                        )

                        st.caption(
                            f"{priority_icon} {task_priority} Priority"
                            f" | Status: {task_status}"
                            f" | ID: {task_id}"
                        )

                        due_date = task.get("due_date")

                        if due_date:

                            st.caption(f"📅 Due: {due_date}")

                        else:

                            st.caption("📅 No deadline")

                    with action_col:

                        if task_status == "Pending":

                            if st.button(
                                "Complete",
                                key=f"complete_{task_id}",
                                use_container_width=True
                            ):

                                completion_result = complete_task(
                                    task_id
                                )

                                if completion_result.get("success"):

                                    st.toast(
                                        "Task completed successfully!"
                                    )

                                    st.rerun()

                                else:

                                    st.error(
                                        completion_result.get(
                                            "error",
                                            "Unable to complete task."
                                        )
                                    )

                        else:

                            st.success("Done ✓")


# ==========================================
# 11. MY REMINDERS
# ==========================================

elif selected_page == "My Reminders":

    st.title("My Reminders")

    st.markdown(
        '<p class="page-subtitle">'
        'Important dates and reminders, all in one place.'
        '</p>',
        unsafe_allow_html=True
    )

    # --------------------------------------
    # CREATE REMINDER
    # --------------------------------------

    st.markdown("### Create a Reminder")

    with st.container(border=True):

        with st.form("create_reminder_form"):

            reminder_title = st.text_input(
                "Reminder Title",
                placeholder="e.g. Submit hackathon PPT"
            )

            reminder_date = st.date_input(
                "Reminder Date",
                min_value=datetime.now(TIMEZONE).date(),
                value=datetime.now(TIMEZONE).date(),
                key="new_reminder_date"
            )

            reminder_submitted = st.form_submit_button(
                "＋ Create Reminder",
                use_container_width=True
            )

            if reminder_submitted:

                if not reminder_title.strip():
                    st.error("Please enter a reminder title.")

                else:
                    reminder_result = create_reminder(
                        title=reminder_title,
                        reminder_date=reminder_date.isoformat()
                    )

                    if reminder_result.get("success"):
                        st.success("Reminder created successfully!")
                        st.rerun()

                    else:
                        st.error(
                            reminder_result.get(
                                "error",
                                "Unable to create reminder."
                            )
                        )

    st.divider()

    # --------------------------------------
    # FILTER AND MANAGE REMINDERS
    # --------------------------------------

    st.markdown("### Manage Your Reminders")

    reminder_filter_col1, reminder_filter_col2 = st.columns(2)

    with reminder_filter_col1:
        reminder_status_filter = st.selectbox(
            "Status",
            ["All", "Pending", "Completed"],
            key="reminder_status_filter"
        )

    with reminder_filter_col2:
        reminder_date_filter = st.selectbox(
            "Date",
            ["All Dates", "Today", "Upcoming", "Past"],
            key="reminder_date_filter"
        )

    reminders = fetch_reminders() or []
    reminders = [dict(reminder) for reminder in reminders]

    current_date_string = datetime.now(TIMEZONE).date().isoformat()

    if reminder_status_filter != "All":
        reminders = [
            reminder for reminder in reminders
            if reminder.get("status") == reminder_status_filter
        ]

    if reminder_date_filter == "Today":
        reminders = [
            reminder for reminder in reminders
            if reminder.get("reminder_date") == current_date_string
        ]

    elif reminder_date_filter == "Upcoming":
        reminders = [
            reminder for reminder in reminders
            if reminder.get("reminder_date", "") > current_date_string
        ]

    elif reminder_date_filter == "Past":
        reminders = [
            reminder for reminder in reminders
            if reminder.get("reminder_date", "") < current_date_string
        ]

    reminders.sort(
        key=lambda reminder: (
            reminder.get("reminder_date", ""),
            reminder.get("id", 0)
        )
    )

    st.caption(f"{len(reminders)} reminder(s) match your filters.")

    if not reminders:
        st.info("No reminders match your selected filters.")

    else:
        for reminder in reminders:

            reminder_id = reminder.get("id")
            reminder_title = reminder.get("title", "Untitled reminder")
            reminder_day = reminder.get("reminder_date", "Date not set")
            reminder_status = reminder.get("status", "Pending")

            with st.container(border=True):

                reminder_info_col, reminder_action_col = st.columns(
                    [4, 1.5]
                )

                with reminder_info_col:
                    st.markdown(f"**{reminder_title}**")
                    st.caption(
                        f"📅 {reminder_day}  |  "
                        f"Status: {reminder_status}  |  "
                        f"ID: {reminder_id}"
                    )

                with reminder_action_col:

                    if reminder_status != "Completed":

                        if st.button(
                            "Complete",
                            key=f"complete_reminder_{reminder_id}",
                            use_container_width=True
                        ):

                            action_result = complete_reminder(reminder_id)

                            if action_result.get("success"):
                                st.toast("Reminder marked as completed.")
                                st.rerun()

                            else:
                                st.error(
                                    action_result.get(
                                        "error",
                                        "Unable to complete reminder."
                                    )
                                )

                    else:
                        st.success("Completed ✓")

                    if st.button(
                        "Delete",
                        key=f"delete_reminder_{reminder_id}",
                        use_container_width=True
                    ):

                        delete_result = delete_reminder(reminder_id)

                        if delete_result.get("success"):
                            st.toast("Reminder deleted.")
                            st.rerun()

                        else:
                            st.error(
                                delete_result.get(
                                    "error",
                                    "Unable to delete reminder."
                                )
                            )


# ==========================================
# 12. FOOTER
# ==========================================

st.divider()

st.markdown(
    '<div class="footer">'
    '✦ MyChief AI · Your Personal Chief of Staff'
    '</div>',
    unsafe_allow_html=True
)
