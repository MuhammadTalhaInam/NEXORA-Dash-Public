
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, date

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "database" / "nexora.db"

TASK_STATUSES = ["Not Started", "In Progress", "Completed"]
SUBMISSION_STATUSES = ["Pending", "On Time", "Late"]


def connect(db_path=None):
    path = Path(db_path) if db_path else DEFAULT_DB
    if not path.exists():
        raise FileNotFoundError(f"Database not found: {path}")

    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def valid_date(value, field, required=False):
    if value in (None, ""):
        if required:
            return None, f"{field} is required."
        return None, None

    try:
        parsed = datetime.strptime(str(value), "%Y-%m-%d").date()
        return parsed, None
    except (ValueError, TypeError):
        return None, f"{field} must use YYYY-MM-DD format."


def validate_task(data):
    errors = []

    intern_id = str(data.get("intern_id") or "").strip()
    task_name = str(data.get("task_name") or "").strip()

    if not intern_id:
        errors.append("Select an intern.")

    if not task_name:
        errors.append("Task name is required.")
    elif len(task_name) > 200:
        errors.append("Task name cannot exceed 200 characters.")

    try:
        week = int(data.get("week_number"))
        if week < 1 or week > 104:
            errors.append("Week number must be between 1 and 104.")
    except (ValueError, TypeError, OverflowError):
        errors.append("Enter a valid whole-number week.")

    assigned, err = valid_date(
        data.get("assigned_date"), "Assigned date", required=True
    )
    if err:
        errors.append(err)

    due, err = valid_date(
        data.get("due_date"), "Due date", required=True
    )
    if err:
        errors.append(err)

    completion, err = valid_date(
        data.get("completion_date"), "Completion date"
    )
    if err:
        errors.append(err)

    if assigned and due and due < assigned:
        errors.append("Due date cannot be earlier than assigned date.")

    if assigned and completion and completion < assigned:
        errors.append("Completion date cannot be earlier than assigned date.")

    status = str(data.get("task_status") or "Not Started").strip()
    if status not in TASK_STATUSES:
        errors.append("Select a valid task status.")

    if status == "Completed" and not errors:
        if completion is None:
            errors.append("Completion date is required for completed tasks.")

    return errors


def list_tasks(intern_id=None, search="", task_status="ALL",
               db_path=None):
    query = """
        SELECT
            t.task_id, t.intern_id, i.intern_name,
            t.track, t.task_name, t.week_number,
            t.assigned_date, t.due_date, t.completion_date,
            t.task_status, t.submission_status,
            t.created_at, t.updated_at
        FROM tasks t
        LEFT JOIN interns i ON i.intern_id = t.intern_id
        WHERE 1=1
    """
    params = []

    if intern_id and intern_id != "ALL":
        query += " AND t.intern_id = ?"
        params.append(intern_id)

    if search and str(search).strip():
        term = f"%{str(search).strip()}%"
        query += " AND (t.task_name LIKE ? OR t.intern_id LIKE ?)"
        params.extend([term, term])

    if task_status and task_status != "ALL":
        query += " AND t.task_status = ?"
        params.append(task_status)

    query += """
        ORDER BY
            CASE WHEN t.due_date IS NULL THEN 1 ELSE 0 END,
            t.due_date ASC, t.task_name COLLATE NOCASE
    """

    with connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


def sync_intern_metrics(conn, intern_id):
    stats = conn.execute("""
        SELECT
            COUNT(*) AS assigned,
            SUM(CASE WHEN LOWER(TRIM(task_status)) = 'completed'
                     THEN 1 ELSE 0 END) AS completed,
            SUM(CASE WHEN submission_status = 'On Time'
                     THEN 1 ELSE 0 END) AS on_time,
            SUM(CASE WHEN submission_status IN ('On Time', 'Late')
                     THEN 1 ELSE 0 END) AS submitted
        FROM tasks
        WHERE intern_id = ?
    """, (intern_id,)).fetchone()

    assigned = int(stats["assigned"] or 0)
    completed = int(stats["completed"] or 0)
    on_time = int(stats["on_time"] or 0)
    submitted = int(stats["submitted"] or 0)

    progress = round((completed / assigned) * 100, 2) if assigned else 0.0
    on_time_rate = round((on_time / submitted) * 100, 2) if submitted else 0.0

    conn.execute("""
        UPDATE interns
        SET assigned_tasks = ?,
            completed_tasks = ?,
            progress_percentage = ?,
            on_time_rate = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE intern_id = ?
    """, (assigned, completed, progress, on_time_rate, intern_id))


def save_task(data, db_path=None):
    data = dict(data)
    errors = validate_task(data)

    if errors:
        return {"success": False, "errors": errors}

    intern_id = str(data["intern_id"]).strip()
    is_edit = bool(str(data.get("task_id") or "").strip())
    task_id = str(data.get("task_id") or "").strip() or (
        "TSK-" + uuid.uuid4().hex[:12].upper()
    )

    status = str(data.get("task_status") or "Not Started").strip()
    assigned = str(data["assigned_date"]).strip()
    due = str(data["due_date"]).strip()

    if status == "Completed":
        completion = str(data["completion_date"]).strip()
        submission = "On Time" if completion <= due else "Late"
    else:
        completion = None
        submission = "Pending"

    with connect(db_path) as conn:
        intern = conn.execute("""
            SELECT intern_id, track
            FROM interns
            WHERE intern_id = ?
        """, (intern_id,)).fetchone()

        if intern is None:
            return {
                "success": False,
                "errors": ["Selected intern does not exist in Workspace."]
            }

        existing = conn.execute(
            "SELECT intern_id FROM tasks WHERE task_id = ?",
            (task_id,)
        ).fetchone()

        if is_edit and existing is None:
            return {
                "success": False,
                "errors": [
                    "Task no longer exists. Refresh the register and select "
                    "an existing task before editing."
                ]
            }

        old_intern_id = existing["intern_id"] if existing else None

        if existing:
            conn.execute("""
                UPDATE tasks
                SET intern_id = ?,
                    track = ?,
                    task_name = ?,
                    week_number = ?,
                    assigned_date = ?,
                    due_date = ?,
                    completion_date = ?,
                    task_status = ?,
                    submission_status = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE task_id = ?
            """, (
                intern_id, intern["track"],
                str(data["task_name"]).strip(),
                int(data["week_number"]),
                assigned, due, completion,
                status, submission, task_id
            ))
            action = "updated"
        else:
            conn.execute("""
                INSERT INTO tasks (
                    task_id, intern_id, track, task_name,
                    week_number, assigned_date, due_date,
                    completion_date, task_status, submission_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                task_id, intern_id, intern["track"],
                str(data["task_name"]).strip(),
                int(data["week_number"]),
                assigned, due, completion,
                status, submission
            ))
            action = "created"

        if old_intern_id and old_intern_id != intern_id:
            sync_intern_metrics(conn, old_intern_id)

        sync_intern_metrics(conn, intern_id)

    return {
        "success": True,
        "action": action,
        "task_id": task_id,
        "submission_status": submission
    }


def delete_task(task_id, confirm=False, db_path=None):
    if not confirm:
        return {
            "success": False,
            "errors": ["Task deletion requires explicit confirmation."]
        }

    with connect(db_path) as conn:
        row = conn.execute(
            "SELECT intern_id FROM tasks WHERE task_id = ?",
            (str(task_id),)
        ).fetchone()

        if row is None:
            return {
                "success": False,
                "errors": ["Task record not found."]
            }

        intern_id = row["intern_id"]

        conn.execute(
            "DELETE FROM tasks WHERE task_id = ?",
            (str(task_id),)
        )

        sync_intern_metrics(conn, intern_id)

    return {"success": True, "task_id": str(task_id)}
