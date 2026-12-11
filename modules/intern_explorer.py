
import sqlite3
from pathlib import Path
from datetime import datetime
import pandas as pd
import math


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "database" / "nexora.db"

STATUSES = [
    "Not Set",
    "In Progress",
    "Completed",
    "Ended - Incomplete"
]

MODES = [
    "Not Set",
    "Online-Remote",
    "Onsite",
    "Hybrid"
]

PERFORMANCE_CATEGORIES = [
    "Not Set",
    "Excellent",
    "Good",
    "Average",
    "Needs Improvement"
]


def connect(db_path=None):
    path = Path(db_path) if db_path else DEFAULT_DB
    if not path.exists():
        raise FileNotFoundError(f"Database not found: {path}")

    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_filter_options(db_path=None):
    with connect(db_path) as conn:
        tracks = conn.execute("""
            SELECT track FROM demo_interns
            WHERE track IS NOT NULL AND TRIM(track) != ''
            UNION
            SELECT track FROM interns
            WHERE track IS NOT NULL AND TRIM(track) != ''
            ORDER BY track
        """).fetchall()

        statuses = conn.execute("""
            SELECT internship_status FROM interns
            WHERE internship_status IS NOT NULL
            UNION
            SELECT internship_status FROM demo_interns
            WHERE internship_status IS NOT NULL
            ORDER BY internship_status
        """).fetchall()

    return {
        "tracks": [r[0] for r in tracks],
        "statuses": sorted(set(
            [r[0] for r in statuses] + STATUSES
        ))
    }


def get_interns(search="", track="ALL", status="ALL",
                active_only=False, db_path=None):
    query = """
        SELECT
            intern_id, intern_name, track,
            joining_date, internship_duration,
            duration_weeks, internship_end_date,
            internship_mode, assigned_tasks,
            completed_tasks, progress_percentage,
            on_time_rate, performance_score,
            internship_status, performance_category,
            is_active, created_at, updated_at
        FROM interns
        WHERE 1=1
    """
    params = []

    if search and search.strip():
        term = f"%{search.strip()}%"
        query += """
            AND (
                intern_id LIKE ?
                OR intern_name LIKE ?
                OR track LIKE ?
            )
        """
        params.extend([term, term, term])

    if track and track != "ALL":
        query += " AND track = ?"
        params.append(track)

    if status and status != "ALL":
        query += " AND internship_status = ?"
        params.append(status)

    if active_only:
        query += " AND is_active = 1"

    query += " ORDER BY updated_at DESC, intern_name COLLATE NOCASE"

    with connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()

    return pd.DataFrame([dict(row) for row in rows])


def get_intern_detail(intern_id, db_path=None):
    with connect(db_path) as conn:
        intern = conn.execute(
            "SELECT * FROM interns WHERE intern_id = ?",
            (intern_id,)
        ).fetchone()

        if intern is None:
            return None

        tasks = conn.execute("""
            SELECT *
            FROM tasks
            WHERE intern_id = ?
            ORDER BY
                CASE WHEN due_date IS NULL THEN 1 ELSE 0 END,
                due_date DESC,
                task_name
        """, (intern_id,)).fetchall()

    return {
        "intern": dict(intern),
        "tasks": [dict(row) for row in tasks]
    }


def validate_intern(data):
    errors = []

    intern_id = str(data.get("intern_id", "")).strip()
    intern_name = str(data.get("intern_name", "")).strip()
    track = str(data.get("track", "")).strip()

    if not intern_id:
        errors.append("Intern ID is required.")

    if not intern_name:
        errors.append("Intern name is required.")

    if not track:
        errors.append("Internship track is required.")

    for field in ["duration_weeks", "assigned_tasks", "completed_tasks"]:
        value = data.get(field, 0)
        try:
            number = int(value or 0)
            if number < 0:
                errors.append(f"{field.replace('_', ' ').title()} cannot be negative.")
        except (ValueError, TypeError, OverflowError):
            errors.append(f"{field.replace('_', ' ').title()} must be a whole number.")

    try:
        assigned = int(data.get("assigned_tasks") or 0)
        completed = int(data.get("completed_tasks") or 0)
        if completed > assigned:
            errors.append("Completed tasks cannot exceed assigned tasks.")
    except (ValueError, TypeError, OverflowError):
        pass

    try:
        progress = float(data.get("progress_percentage") or 0)
        if not math.isfinite(progress):
            errors.append("Progress must be a finite number.")
        elif not 0 <= progress <= 100:
            errors.append("Progress must be between 0 and 100.")
    except (ValueError, TypeError, OverflowError):
        errors.append("Progress must be a valid number.")

    for field in ["on_time_rate", "performance_score"]:
        value = data.get(field)
        if value not in (None, ""):
            try:
                number = float(value)
                if not math.isfinite(number):
                    errors.append(
                        f"{field.replace('_', ' ').title()} must be a finite number."
                    )
                elif not 0 <= number <= 100:
                    errors.append(
                        f"{field.replace('_', ' ').title()} must be between 0 and 100."
                    )
            except (ValueError, TypeError, OverflowError):
                errors.append(
                    f"{field.replace('_', ' ').title()} must be a valid number."
                )

    for field in ["joining_date", "internship_end_date"]:
        value = data.get(field)
        if value:
            try:
                datetime.strptime(str(value), "%Y-%m-%d")
            except ValueError:
                errors.append(f"{field.replace('_', ' ').title()} must use YYYY-MM-DD format.")

    if data.get("internship_status") not in STATUSES:
        errors.append("Select a valid internship status.")

    if data.get("performance_category") not in PERFORMANCE_CATEGORIES:
        errors.append("Select a valid performance category.")

    if data.get("internship_mode") not in MODES:
        errors.append("Select a valid internship mode.")

    return errors


def save_intern(data, db_path=None):
    data = dict(data)

    data.setdefault("internship_status", "Not Set")
    data.setdefault("performance_category", "Not Set")
    data.setdefault("internship_mode", "Not Set")
    data.setdefault("duration_weeks", 0)
    data.setdefault("assigned_tasks", 0)
    data.setdefault("completed_tasks", 0)
    data.setdefault("progress_percentage", 0)
    data.setdefault("on_time_rate", 0)
    data.setdefault("performance_score", None)
    data.setdefault("is_active", 1)

    errors = validate_intern(data)
    if errors:
        return {"success": False, "errors": errors}

    values = {
        "intern_id": str(data["intern_id"]).strip(),
        "intern_name": str(data["intern_name"]).strip(),
        "track": str(data["track"]).strip(),
        "joining_date": data.get("joining_date") or None,
        "internship_duration": data.get("internship_duration") or None,
        "duration_weeks": int(data.get("duration_weeks") or 0),
        "internship_end_date": data.get("internship_end_date") or None,
        "internship_mode": data.get("internship_mode") or "Not Set",
        "assigned_tasks": int(data.get("assigned_tasks") or 0),
        "completed_tasks": int(data.get("completed_tasks") or 0),
        "progress_percentage": float(data.get("progress_percentage") or 0),
        "on_time_rate": float(data.get("on_time_rate") or 0),
        "performance_score": (
            float(data["performance_score"])
            if data.get("performance_score") not in (None, "")
            else None
        ),
        "internship_status": data.get("internship_status") or "Not Set",
        "performance_category": data.get("performance_category") or "Not Set",
        "is_active": 1 if data.get("is_active") else 0
    }

    with connect(db_path) as conn:
        existing = conn.execute(
            "SELECT 1 FROM interns WHERE intern_id = ?",
            (values["intern_id"],)
        ).fetchone()

        if existing:
            columns = [k for k in values if k != "intern_id"]
            assignments = ", ".join(f"{col} = ?" for col in columns)
            params = [values[col] for col in columns]
            params.append(values["intern_id"])

            conn.execute(
                f"""
                UPDATE interns
                SET {assignments}, updated_at = CURRENT_TIMESTAMP
                WHERE intern_id = ?
                """,
                params
            )
            action = "updated"
        else:
            columns = list(values.keys())
            placeholders = ", ".join(["?"] * len(columns))

            conn.execute(
                f"""
                INSERT INTO interns ({", ".join(columns)})
                VALUES ({placeholders})
                """,
                [values[col] for col in columns]
            )
            action = "created"

    return {
        "success": True,
        "action": action,
        "intern_id": values["intern_id"]
    }


def delete_intern(intern_id, confirm=False, db_path=None):
    if not confirm:
        return {
            "success": False,
            "errors": ["Deletion requires explicit confirmation."]
        }

    with connect(db_path) as conn:
        exists = conn.execute(
            "SELECT 1 FROM interns WHERE intern_id = ?",
            (intern_id,)
        ).fetchone()

        if not exists:
            return {
                "success": False,
                "errors": ["Intern record not found."]
            }

        # Remove linked tasks first because the schema has no cascade rule.
        conn.execute("DELETE FROM tasks WHERE intern_id = ?", (intern_id,))
        conn.execute("DELETE FROM interns WHERE intern_id = ?", (intern_id,))

    return {"success": True, "intern_id": intern_id}


def get_intern_summary(db_path=None):
    with connect(db_path) as conn:
        result = conn.execute("""
            SELECT
                COUNT(*) AS total_interns,
                COALESCE(AVG(progress_percentage), 0) AS average_progress,
                COALESCE(SUM(assigned_tasks), 0) AS assigned_tasks,
                COALESCE(SUM(completed_tasks), 0) AS completed_tasks
            FROM interns
        """).fetchone()

    return dict(result)
