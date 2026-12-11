
import sqlite3
import uuid
import math
import pandas as pd
from datetime import datetime
from pathlib import Path

INTERN_REQUIRED = ["intern_id", "intern_name", "track"]
TASK_REQUIRED = [
    "intern_id", "task_name", "week_number",
    "assigned_date", "due_date", "task_status"
]

INTERN_DEFAULTS = {
    "joining_date": None,
    "internship_duration": None,
    "duration_weeks": 0,
    "internship_end_date": None,
    "internship_mode": "Not Set",
    "assigned_tasks": 0,
    "completed_tasks": 0,
    "progress_percentage": 0,
    "on_time_rate": 0,
    "performance_score": None,
    "internship_status": "Not Set",
    "performance_category": "Not Set",
    "is_active": 1
}

INTERN_FIELDS = [
    "intern_id", "intern_name", "track", "joining_date",
    "internship_duration", "duration_weeks",
    "internship_end_date", "internship_mode",
    "assigned_tasks", "completed_tasks",
    "progress_percentage", "on_time_rate",
    "performance_score", "internship_status",
    "performance_category", "is_active"
]

TASK_FIELDS = [
    "task_id", "intern_id", "track", "task_name",
    "week_number", "assigned_date", "due_date",
    "completion_date", "task_status", "submission_status"
]

def _clean(value):
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        try:
            value = value.item()
        except Exception:
            pass
    if isinstance(value, str):
        value = value.strip()
        return value if value else None
    return value

def _date(value):
    if value in (None, ""):
        return None
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.strftime("%Y-%m-%d")
    try:
        return pd.to_datetime(value, errors="raise").strftime("%Y-%m-%d")
    except Exception:
        return str(value)

def read_upload(contents, filename):
    if not contents:
        raise ValueError("No file content received.")
    import base64
    try:
        _, encoded = contents.split(",", 1)
        raw = base64.b64decode(encoded)
        name = (filename or "").lower()
        if name.endswith(".csv"):
            frame = pd.read_csv(__import__("io").BytesIO(raw))
        elif name.endswith((".xlsx", ".xls")):
            frame = pd.read_excel(__import__("io").BytesIO(raw))
        else:
            raise ValueError("Only CSV and Excel files are supported.")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Unable to read file: {exc}")

    frame.columns = [str(c).strip().lower().replace(" ", "_") for c in frame.columns]
    return frame

def validate_frame(frame, dataset, db_path):
    dataset = dataset.lower().strip()
    if dataset not in ("interns", "tasks"):
        raise ValueError("Dataset must be interns or tasks.")

    required = INTERN_REQUIRED if dataset == "interns" else TASK_REQUIRED
    errors = []
    records = []

    if frame is None or frame.empty:
        return {"records": [], "errors": [{"row": 0, "message": "File contains no data."}],
                "valid_count": 0, "invalid_count": 0, "duplicate_count": 0}

    frame = frame.copy()
    frame.columns = [str(c).strip().lower().replace(" ", "_") for c in frame.columns]

    missing = [c for c in required if c not in frame.columns]
    if missing:
        return {"records": [], "errors": [
            {"row": 0, "message": "Missing required columns: " + ", ".join(missing)}
        ], "valid_count": 0, "invalid_count": len(frame), "duplicate_count": 0}

    with sqlite3.connect(str(db_path)) as conn:
        existing = set()
        if dataset == "interns":
            existing = {str(r[0]).strip().lower() for r in
                        conn.execute("SELECT intern_id FROM interns")}
        else:
            existing = {str(r[0]).strip().lower() for r in
                        conn.execute("SELECT task_id FROM tasks")}

        intern_ids = {str(r[0]).strip().lower() for r in
                      conn.execute("SELECT intern_id FROM interns")}

    seen = set()
    duplicate_count = 0

    for index, raw in frame.iterrows():
        row_number = int(index) + 2
        item = {str(k): _clean(v) for k, v in raw.to_dict().items()}
        row_errors = []

        if dataset == "interns":
            for key, value in INTERN_DEFAULTS.items():
                item.setdefault(key, value)
                if item.get(key) is None:
                    item[key] = value

            item["intern_id"] = str(item.get("intern_id") or "").strip()
            item["intern_name"] = str(item.get("intern_name") or "").strip()
            item["track"] = str(item.get("track") or "").strip()

            if not item["intern_id"]:
                row_errors.append("Intern ID is required.")
            if not item["intern_name"]:
                row_errors.append("Intern name is required.")
            if not item["track"]:
                row_errors.append("Track is required.")

            key = item["intern_id"].lower()
            if key and (key in existing or key in seen):
                row_errors.append("Duplicate intern ID.")
                duplicate_count += 1
            if key:
                seen.add(key)

            for field in ["joining_date", "internship_end_date"]:
                if item.get(field):
                    try:
                        item[field] = _date(item[field])
                        datetime.strptime(item[field], "%Y-%m-%d")
                    except Exception:
                        row_errors.append(f"{field} must be YYYY-MM-DD.")

            for field in ["duration_weeks", "assigned_tasks", "completed_tasks"]:
                try:
                    n = int(item.get(field) or 0)
                    if n < 0:
                        raise ValueError()
                    item[field] = n
                except Exception:
                    row_errors.append(f"{field} must be a non-negative whole number.")

            if item["completed_tasks"] > item["assigned_tasks"]:
                row_errors.append("Completed tasks cannot exceed assigned tasks.")

            for field in ["progress_percentage", "on_time_rate", "performance_score"]:
                if item.get(field) in (None, ""):
                    continue
                try:
                    n = float(item[field])
                    if not math.isfinite(n) or not 0 <= n <= 100:
                        raise ValueError()
                    item[field] = n
                except Exception:
                    row_errors.append(f"{field} must be between 0 and 100.")

            allowed_status = ["Not Set", "In Progress", "Completed", "Ended - Incomplete"]
            allowed_mode = ["Not Set", "Online-Remote", "Onsite", "Hybrid"]
            allowed_category = ["Not Set", "Excellent", "Good", "Average", "Needs Improvement"]

            if item["internship_status"] not in allowed_status:
                row_errors.append("Invalid internship_status.")
            if item["internship_mode"] not in allowed_mode:
                row_errors.append("Invalid internship_mode.")
            if item["performance_category"] not in allowed_category:
                row_errors.append("Invalid performance_category.")

            item["is_active"] = 1 if str(item.get("is_active", 1)).lower() not in ("0", "false", "no") else 0

        else:
            item["intern_id"] = str(item.get("intern_id") or "").strip()
            item["task_name"] = str(item.get("task_name") or "").strip()
            item["task_id"] = str(item.get("task_id") or ("TSK-" + uuid.uuid4().hex[:12].upper()))
            item["task_status"] = str(item.get("task_status") or "Not Started").strip()

            if not item["intern_id"]:
                row_errors.append("Intern ID is required.")
            elif item["intern_id"].lower() not in intern_ids:
                row_errors.append("Intern ID does not exist in Workspace.")

            if not item["task_name"]:
                row_errors.append("Task name is required.")
            elif len(item["task_name"]) > 200:
                row_errors.append("Task name exceeds 200 characters.")

            try:
                item["week_number"] = int(item["week_number"])
                if not 1 <= item["week_number"] <= 104:
                    raise ValueError()
            except Exception:
                row_errors.append("Week number must be 1–104.")

            for field in ["assigned_date", "due_date", "completion_date"]:
                try:
                    item[field] = _date(item.get(field))
                    if field != "completion_date" or item[field]:
                        datetime.strptime(item[field], "%Y-%m-%d")
                except Exception:
                    row_errors.append(f"{field} must be YYYY-MM-DD.")

            if item.get("assigned_date") and item.get("due_date"):
                if item["due_date"] < item["assigned_date"]:
                    row_errors.append("Due date cannot precede assigned date.")

            if item["task_status"] not in ["Not Started", "In Progress", "Completed"]:
                row_errors.append("Invalid task_status.")

            if item["task_status"] == "Completed" and not item.get("completion_date"):
                row_errors.append("Completed task requires completion_date.")

            if item.get("completion_date") and item.get("assigned_date"):
                if item["completion_date"] < item["assigned_date"]:
                    row_errors.append("Completion date cannot precede assigned date.")

            key = item["task_id"].lower()
            if key in existing or key in seen:
                row_errors.append("Duplicate task ID.")
                duplicate_count += 1
            seen.add(key)

        records.append({"row": row_number, "data": item, "errors": row_errors})

        if row_errors:
            errors.append({"row": row_number, "message": "; ".join(row_errors)})

    valid_count = sum(not r["errors"] for r in records)
    return {
        "records": records,
        "errors": errors,
        "valid_count": valid_count,
        "invalid_count": len(records) - valid_count,
        "duplicate_count": duplicate_count
    }

def commit_import(validation, dataset, db_path):
    dataset = dataset.lower().strip()
    if dataset not in ("interns", "tasks"):
        raise ValueError("Dataset must be interns or tasks.")
    if validation["invalid_count"]:
        raise ValueError("Import blocked: fix all invalid rows before importing.")
    records = [r["data"] for r in validation["records"]]
    if not records:
        raise ValueError("Nothing to import.")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("BEGIN IMMEDIATE")

        if dataset == "interns":
            for item in records:
                values = {k: item.get(k) for k in INTERN_FIELDS}
                cols = list(values)
                conn.execute(
                    f"INSERT INTO interns ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})",
                    [values[k] for k in cols]
                )
        else:
            for item in records:
                intern = conn.execute(
                    "SELECT track FROM interns WHERE intern_id = ?",
                    (item["intern_id"],)
                ).fetchone()
                if not intern:
                    raise ValueError(f"Intern {item['intern_id']} no longer exists.")

                assigned = item["assigned_date"]
                due = item["due_date"]
                completion = item.get("completion_date")
                status = item["task_status"]
                submission = (
                    "On Time" if completion and completion <= due
                    else "Late" if completion else "Pending"
                )
                values = {
                    "task_id": item["task_id"],
                    "intern_id": item["intern_id"],
                    "track": item.get("track") or intern["track"],
                    "task_name": item["task_name"],
                    "week_number": item["week_number"],
                    "assigned_date": assigned,
                    "due_date": due,
                    "completion_date": completion,
                    "task_status": status,
                    "submission_status": submission
                }
                cols = list(values)
                conn.execute(
                    f"INSERT INTO tasks ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})",
                    [values[k] for k in cols]
                )

            changed = sorted(set(x["intern_id"] for x in records))
            for intern_id in changed:
                stats = conn.execute("""
                    SELECT COUNT(*) AS assigned,
                    SUM(CASE WHEN task_status='Completed' THEN 1 ELSE 0 END) AS completed,
                    SUM(CASE WHEN submission_status='On Time' THEN 1 ELSE 0 END) AS on_time,
                    SUM(CASE WHEN submission_status IN ('On Time','Late') THEN 1 ELSE 0 END) AS submitted
                    FROM tasks WHERE intern_id=?
                """, (intern_id,)).fetchone()
                assigned_n = stats["assigned"] or 0
                completed_n = stats["completed"] or 0
                on_time_n = stats["on_time"] or 0
                submitted_n = stats["submitted"] or 0
                progress = round(completed_n / assigned_n * 100, 2) if assigned_n else 0
                rate = round(on_time_n / submitted_n * 100, 2) if submitted_n else 0
                conn.execute("""
                    UPDATE interns SET assigned_tasks=?, completed_tasks=?,
                    progress_percentage=?, on_time_rate=?, updated_at=CURRENT_TIMESTAMP
                    WHERE intern_id=?
                """, (assigned_n, completed_n, progress, rate, intern_id))

        conn.commit()
        return {"success": True, "imported": len(records), "dataset": dataset}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
