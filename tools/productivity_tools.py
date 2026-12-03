
import sqlite3

from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

from database.db import DB_PATH


# ----------------------------------
# DATE UTILITIES
# ----------------------------------

TIMEZONE = ZoneInfo("Asia/Kolkata")


def today():

    return datetime.now(TIMEZONE).date()


def current_timestamp():

    return datetime.now(
        TIMEZONE
    ).isoformat(timespec="seconds")


def validate_date(date_string, allow_past=False):

    try:

        parsed_date = datetime.strptime(
            date_string,
            "%Y-%m-%d"
        ).date()

        return allow_past or parsed_date >= today()

    except (ValueError, TypeError):

        return False


# ----------------------------------
# 1. CREATE TASK
# ----------------------------------

def create_task(title, due_date, priority):

    title = title.strip()

    if not title:
        return {
            "success": False,
            "error": "Task title cannot be empty."
        }

    if priority not in ["Low", "Medium", "High"]:
        return {
            "success": False,
            "error": "Invalid priority."
        }

    if due_date and not validate_date(
        due_date,
        allow_past=True
    ):
        return {
            "success": False,
            "error": "Invalid date. Use YYYY-MM-DD."
        }

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO tasks
        (title, due_date, priority)
        VALUES (?, ?, ?)
    """, (
        title,
        due_date or None,
        priority
    ))

    task_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return {
        "success": True,
        "task_id": task_id,
        "title": title,
        "due_date": due_date or "Not specified",
        "priority": priority
    }


# ----------------------------------
# 2. LIST TASKS
# ----------------------------------

def list_tasks(status):

    if status not in ["all", "pending", "completed"]:
        return {
            "success": False,
            "error": "Invalid task status."
        }

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if status == "all":

        cursor.execute("""
            SELECT *
            FROM tasks
            ORDER BY id DESC
        """)

    else:

        cursor.execute("""
            SELECT *
            FROM tasks
            WHERE status = ?
            ORDER BY id DESC
        """, (status.capitalize(),))

    tasks = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return {
        "success": True,
        "tasks": tasks
    }


# ----------------------------------
# 3. COMPLETE TASK
# ----------------------------------

def complete_task(task_id):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT status
        FROM tasks
        WHERE id = ?
    """, (task_id,))

    task = cursor.fetchone()

    if task is None:

        conn.close()

        return {
            "success": False,
            "error": "Task not found."
        }

    if task[0] == "Completed":

        conn.close()

        return {
            "success": False,
            "error": f"Task {task_id} is already completed."
        }

    completion_time = current_timestamp()

    cursor.execute("""
        UPDATE tasks
        SET
            status = 'Completed',
            completed_at = ?
        WHERE id = ?
    """, (
        completion_time,
        task_id
    ))

    conn.commit()
    conn.close()

    return {
        "success": True,
        "message": f"Task {task_id} completed.",
        "completed_at": completion_time
    }


# ----------------------------------
# 4. CREATE REMINDER
# ----------------------------------

def create_reminder(title, reminder_date):

    title = title.strip()

    if not title:
        return {
            "success": False,
            "error": "Reminder title cannot be empty."
        }

    if not validate_date(reminder_date):
        return {
            "success": False,
            "error": "Invalid reminder date."
        }

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO reminders
        (title, reminder_date)
        VALUES (?, ?)
    """, (
        title,
        reminder_date
    ))

    reminder_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return {
        "success": True,
        "reminder_id": reminder_id,
        "title": title,
        "date": reminder_date
    }


# ----------------------------------
# 5. LIST REMINDERS
# ----------------------------------

def list_reminders():

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM reminders
        ORDER BY reminder_date ASC
    """)

    reminders = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return {
        "success": True,
        "reminders": reminders
    }


# ----------------------------------
# 6. DAILY PLANNER DATA
# ----------------------------------

def get_daily_planning_data():

    current_date = today()
    current_date_string = current_date.isoformat()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM tasks
        WHERE status = 'Pending'
        ORDER BY
            CASE priority
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                WHEN 'Low' THEN 3
                ELSE 4
            END,
            CASE
                WHEN due_date IS NULL THEN 1
                ELSE 0
            END,
            due_date ASC
    """)

    pending_tasks = [
        dict(row)
        for row in cursor.fetchall()
    ]

    cursor.execute("""
        SELECT *
        FROM reminders
        WHERE reminder_date >= ?
        ORDER BY reminder_date ASC
    """, (current_date_string,))

    upcoming_reminders = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    overdue_tasks = []
    due_today_tasks = []
    upcoming_tasks = []
    tasks_without_deadline = []

    for task in pending_tasks:

        due_date = task.get("due_date")

        if not due_date:

            tasks_without_deadline.append(task)

        elif due_date < current_date_string:

            overdue_tasks.append(task)

        elif due_date == current_date_string:

            due_today_tasks.append(task)

        else:

            upcoming_tasks.append(task)

    return {
        "success": True,
        "date": current_date_string,
        "day": current_date.strftime("%A"),
        "timezone": "Asia/Kolkata",

        "summary": {
            "total_pending": len(pending_tasks),
            "overdue": len(overdue_tasks),
            "due_today": len(due_today_tasks),
            "upcoming": len(upcoming_tasks),
            "without_deadline": len(tasks_without_deadline),
            "upcoming_reminders": len(upcoming_reminders)
        },

        "overdue_tasks": overdue_tasks,
        "due_today_tasks": due_today_tasks,
        "upcoming_tasks": upcoming_tasks,
        "tasks_without_deadline": tasks_without_deadline,
        "upcoming_reminders": upcoming_reminders
    }


# ----------------------------------
# 7. SMART PRODUCTIVITY INSIGHTS
# ----------------------------------

def get_productivity_insights(period="week"):

    if period not in ["week", "month", "all"]:

        return {
            "success": False,
            "error": "Invalid period. Choose week, month, or all."
        }

    current_date = today()

    if period == "week":

        # Week starts on Monday
        start_date = (
            current_date
            - timedelta(days=current_date.weekday())
        )

        period_label = "This Week"

    elif period == "month":

        start_date = current_date.replace(day=1)

        period_label = "This Month"

    else:

        start_date = None

        period_label = "All Time"

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Overall task statistics
    cursor.execute("""
        SELECT
            COUNT(*) AS total_tasks,

            SUM(
                CASE WHEN status = 'Completed'
                THEN 1 ELSE 0 END
            ) AS completed_tasks,

            SUM(
                CASE WHEN status = 'Pending'
                THEN 1 ELSE 0 END
            ) AS pending_tasks

        FROM tasks
    """)

    overall = dict(cursor.fetchone())

    total_tasks = overall["total_tasks"] or 0
    completed_total = overall["completed_tasks"] or 0
    pending_total = overall["pending_tasks"] or 0

    completion_rate = (
        round((completed_total / total_tasks) * 100, 2)
        if total_tasks else 0
    )

    # Period-specific completed tasks
    if period == "all":

        cursor.execute("""
            SELECT *
            FROM tasks
            WHERE status = 'Completed'
              AND completed_at IS NOT NULL
            ORDER BY completed_at DESC
        """)

    else:

        start_datetime = datetime.combine(
            start_date,
            time.min,
            tzinfo=TIMEZONE
        ).isoformat(timespec="seconds")

        end_datetime = datetime.combine(
            current_date + timedelta(days=1),
            time.min,
            tzinfo=TIMEZONE
        ).isoformat(timespec="seconds")

        cursor.execute("""
            SELECT *
            FROM tasks
            WHERE status = 'Completed'
              AND completed_at >= ?
              AND completed_at < ?
            ORDER BY completed_at DESC
        """, (
            start_datetime,
            end_datetime
        ))

    completed_tasks = [
        dict(row)
        for row in cursor.fetchall()
    ]

    period_completed = len(completed_tasks)

    # Priority breakdown
    priority_breakdown = {
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    for task in completed_tasks:

        priority = task.get("priority")

        if priority in priority_breakdown:
            priority_breakdown[priority] += 1

    # Pending task statistics
    current_date_string = current_date.isoformat()

    cursor.execute("""
        SELECT
            SUM(
                CASE
                    WHEN due_date < ?
                    THEN 1 ELSE 0
                END
            ) AS overdue_tasks,

            SUM(
                CASE
                    WHEN due_date = ?
                    THEN 1 ELSE 0
                END
            ) AS due_today_tasks

        FROM tasks
        WHERE status = 'Pending'
    """, (
        current_date_string,
        current_date_string
    ))

    pending_analysis = dict(cursor.fetchone())

    overdue_count = pending_analysis["overdue_tasks"] or 0
    due_today_count = pending_analysis["due_today_tasks"] or 0

    # Daily completion trend
    trend_days = 7 if period == "week" else 30

    if period == "all":
        trend_days = 7

    trend_start = current_date - timedelta(
        days=trend_days - 1
    )

    trend_start_datetime = datetime.combine(
        trend_start,
        time.min,
        tzinfo=TIMEZONE
    ).isoformat(timespec="seconds")

    trend_end_datetime = datetime.combine(
        current_date + timedelta(days=1),
        time.min,
        tzinfo=TIMEZONE
    ).isoformat(timespec="seconds")

    cursor.execute("""
        SELECT completed_at
        FROM tasks
        WHERE status = 'Completed'
          AND completed_at >= ?
          AND completed_at < ?
    """, (
        trend_start_datetime,
        trend_end_datetime
    ))

    trend_rows = cursor.fetchall()

    daily_counts = {}

    for i in range(trend_days):

        date_string = (
            trend_start + timedelta(days=i)
        ).isoformat()

        daily_counts[date_string] = 0

    for row in trend_rows:

        completion_date = datetime.fromisoformat(
            row["completed_at"]
        ).date().isoformat()

        if completion_date in daily_counts:
            daily_counts[completion_date] += 1

    daily_trend = [
        {
            "date": date_string,
            "completed": count
        }
        for date_string, count in daily_counts.items()
    ]

    conn.close()

    return {
        "success": True,

        "period": period,
        "period_label": period_label,
        "start_date": (
            start_date.isoformat()
            if start_date else "All recorded dates"
        ),
        "end_date": current_date.isoformat(),
        "timezone": "Asia/Kolkata",

        "overall": {
            "total_tasks": total_tasks,
            "completed_tasks": completed_total,
            "pending_tasks": pending_total,
            "completion_rate": completion_rate
        },

        "period_statistics": {
            "completed_tasks": period_completed,
            "high_priority_completed": priority_breakdown["High"],
            "medium_priority_completed": priority_breakdown["Medium"],
            "low_priority_completed": priority_breakdown["Low"]
        },

        "pending_analysis": {
            "overdue_tasks": overdue_count,
            "due_today_tasks": due_today_count
        },

        "priority_breakdown": priority_breakdown,

        "completed_task_details": completed_tasks,

        "daily_trend": daily_trend
    }

# ----------------------------------
# 8. UPCOMING DEADLINES
# ----------------------------------

def get_upcoming_deadlines(days=7):

    if not isinstance(days, int) or isinstance(days, bool) or days < 0:
        return {
            "success": False,
            "error": "Days must be a non-negative integer."
        }

    current_date = today()
    current_date_string = current_date.isoformat()

    end_date = (
        current_date + timedelta(days=days)
    ).isoformat()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM tasks
        WHERE status = 'Pending'
          AND due_date IS NOT NULL
          AND due_date <= ?
        ORDER BY due_date ASC
    """, (end_date,))

    tasks = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    overdue = []
    due_today = []
    upcoming = []

    for task in tasks:

        due_date = task["due_date"]

        if due_date < current_date_string:
            overdue.append(task)

        elif due_date == current_date_string:
            due_today.append(task)

        else:
            upcoming.append(task)

    return {
        "success": True,
        "overdue_tasks": overdue,
        "due_today_tasks": due_today,
        "upcoming_tasks": upcoming,
        "summary": {
            "overdue": len(overdue),
            "due_today": len(due_today),
            "upcoming": len(upcoming)
        }
    }

# ----------------------------------
# 9. COMPLETE REMINDER
# ----------------------------------

def complete_reminder(reminder_id):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT status
        FROM reminders
        WHERE id = ?
    """, (reminder_id,))

    reminder = cursor.fetchone()

    if reminder is None:

        conn.close()

        return {
            "success": False,
            "error": "Reminder not found."
        }

    if reminder[0] == "Completed":

        conn.close()

        return {
            "success": False,
            "error": "Reminder is already completed."
        }

    cursor.execute("""
        UPDATE reminders
        SET status = 'Completed'
        WHERE id = ?
    """, (reminder_id,))

    conn.commit()
    conn.close()

    return {
        "success": True,
        "message": f"Reminder {reminder_id} completed."
    }


# ----------------------------------
# 10. DELETE REMINDER
# ----------------------------------

def delete_reminder(reminder_id):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM reminders
        WHERE id = ?
    """, (reminder_id,))

    deleted = cursor.rowcount

    conn.commit()
    conn.close()

    if deleted == 0:

        return {
            "success": False,
            "error": "Reminder not found."
        }

    return {
        "success": True,
        "message": f"Reminder {reminder_id} deleted."
    }
