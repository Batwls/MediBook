"""SQLite database operations for MediBook."""

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional, Union

from validation import VALID_STATUSES, ValidationError, validate_appointment_data

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "medibook.db"


class DoubleBookingError(ValueError):
    """Raised when a doctor already has an active appointment at the same slot."""


def get_connection(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection configured to return dictionary-like rows."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
    seed_sample_data: bool = True,
) -> None:
    """Create the appointments table if missing and optionally seed demo data."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_name TEXT NOT NULL,
                patient_email TEXT DEFAULT '',
                doctor_name TEXT NOT NULL,
                appointment_date TEXT NOT NULL,
                appointment_time TEXT NOT NULL,
                reason TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Scheduled',
                created_at TEXT NOT NULL
            )
            """
        )

        if seed_sample_data:
            existing_count = conn.execute(
                "SELECT COUNT(*) FROM appointments"
            ).fetchone()[0]
            if existing_count == 0:
                _insert_sample_appointments(conn)


def _insert_sample_appointments(conn: sqlite3.Connection) -> None:
    """Insert fictional demonstration appointments once on an empty database."""
    today = date.today()
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")

    sample_rows = [
        (
            "Emma Becker",
            "emma.becker@example.com",
            "Dr. Sarah Weber",
            today.isoformat(),
            "09:00",
            "Annual check-up",
            "Completed",
            now_iso,
        ),
        (
            "Liam Hoffmann",
            "liam.hoffmann@example.com",
            "Dr. Lukas Meyer",
            today.isoformat(),
            "11:30",
            "Blood pressure follow-up",
            "Scheduled",
            now_iso,
        ),
        (
            "Sophia Wagner",
            "sophia.wagner@example.com",
            "Dr. Amina Patel",
            today.isoformat(),
            "14:00",
            "Seasonal allergy consultation",
            "Scheduled",
            now_iso,
        ),
        (
            "Noah Fischer",
            "",
            "Dr. Sarah Weber",
            (today + timedelta(days=1)).isoformat(),
            "10:00",
            "Vaccination appointment",
            "Scheduled",
            now_iso,
        ),
        (
            "Mia Schneider",
            "mia.schneider@example.com",
            "Dr. Jonas Richter",
            (today + timedelta(days=2)).isoformat(),
            "15:30",
            "Lab results review",
            "Scheduled",
            now_iso,
        ),
        (
            "Felix Braun",
            "felix.braun@example.com",
            "Dr. Lukas Meyer",
            (today + timedelta(days=3)).isoformat(),
            "10:30",
            "General consultation",
            "Cancelled",
            now_iso,
        ),
    ]

    conn.executemany(
        """
        INSERT INTO appointments (
            patient_name,
            patient_email,
            doctor_name,
            appointment_date,
            appointment_time,
            reason,
            status,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        sample_rows,
    )


def has_double_booking(
    doctor_name: str,
    appointment_date: str,
    appointment_time: str,
    exclude_id: Optional[int] = None,
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
) -> bool:
    """Return True if the doctor already has a non-cancelled appointment at that slot."""
    clean_doctor = doctor_name.strip()
    query = """
        SELECT 1
        FROM appointments
        WHERE LOWER(TRIM(doctor_name)) = LOWER(?)
          AND appointment_date = ?
          AND appointment_time = ?
          AND status != 'Cancelled'
    """
    params: List[Any] = [clean_doctor, appointment_date, appointment_time]

    if exclude_id is not None:
        query += " AND id != ?"
        params.append(exclude_id)

    with get_connection(db_path) as conn:
        row = conn.execute(query, params).fetchone()
    return row is not None


def add_appointment(
    patient_name: str,
    doctor_name: str,
    appointment_date: Union[str, date],
    appointment_time: str,
    patient_email: Optional[str] = "",
    reason: Optional[str] = "",
    status: str = "Scheduled",
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
    reference_date: Optional[date] = None,
) -> int:
    """Validate and insert a new appointment, returning its generated ID."""
    (
        clean_patient,
        clean_email,
        clean_doctor,
        clean_date,
        clean_time,
        clean_reason,
        clean_status,
    ) = validate_appointment_data(
        patient_name=patient_name,
        doctor_name=doctor_name,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        status=status,
        patient_email=patient_email,
        reason=reason,
        reference_date=reference_date,
    )

    if clean_status != "Cancelled" and has_double_booking(
        doctor_name=clean_doctor,
        appointment_date=clean_date,
        appointment_time=clean_time,
        db_path=db_path,
    ):
        raise DoubleBookingError(
            f"{clean_doctor} already has an appointment on {clean_date} at {clean_time}."
        )

    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO appointments (
                patient_name,
                patient_email,
                doctor_name,
                appointment_date,
                appointment_time,
                reason,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_patient,
                clean_email,
                clean_doctor,
                clean_date,
                clean_time,
                clean_reason,
                clean_status,
                created_at,
            ),
        )
        return int(cursor.lastrowid)


def get_appointments(
    filter_date: Optional[Union[str, date]] = None,
    filter_status: Optional[str] = None,
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
) -> List[Dict[str, Any]]:
    """Retrieve appointments ordered by date and time, with optional filters."""
    query = """
        SELECT
            id,
            patient_name,
            patient_email,
            doctor_name,
            appointment_date,
            appointment_time,
            reason,
            status,
            created_at
        FROM appointments
        WHERE 1 = 1
    """
    params: List[Any] = []

    if filter_date is not None and str(filter_date).strip():
        date_str = (
            filter_date.isoformat()
            if isinstance(filter_date, date)
            else str(filter_date).strip()
        )
        query += " AND appointment_date = ?"
        params.append(date_str)

    if filter_status is not None and filter_status != "All":
        query += " AND status = ?"
        params.append(filter_status)

    query += " ORDER BY appointment_date ASC, appointment_time ASC, id ASC"

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_appointment_by_id(
    appointment_id: int,
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
) -> Optional[Dict[str, Any]]:
    """Retrieve a single appointment by its ID, or None if not found."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                id,
                patient_name,
                patient_email,
                doctor_name,
                appointment_date,
                appointment_time,
                reason,
                status,
                created_at
            FROM appointments
            WHERE id = ?
            """,
            (appointment_id,),
        ).fetchone()
    return dict(row) if row else None


def update_appointment(
    appointment_id: int,
    patient_name: str,
    doctor_name: str,
    appointment_date: Union[str, date],
    appointment_time: str,
    status: str,
    patient_email: Optional[str] = "",
    reason: Optional[str] = "",
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
    reference_date: Optional[date] = None,
) -> bool:
    """Validate and update an existing appointment. Returns True if updated."""
    existing = get_appointment_by_id(appointment_id, db_path=db_path)
    if existing is None:
        return False

    (
        clean_patient,
        clean_email,
        clean_doctor,
        clean_date,
        clean_time,
        clean_reason,
        clean_status,
    ) = validate_appointment_data(
        patient_name=patient_name,
        doctor_name=doctor_name,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        status=status,
        patient_email=patient_email,
        reason=reason,
        reference_date=reference_date,
    )

    if clean_status != "Cancelled" and has_double_booking(
        doctor_name=clean_doctor,
        appointment_date=clean_date,
        appointment_time=clean_time,
        exclude_id=appointment_id,
        db_path=db_path,
    ):
        raise DoubleBookingError(
            f"{clean_doctor} already has an appointment on {clean_date} at {clean_time}."
        )

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE appointments
            SET patient_name = ?,
                patient_email = ?,
                doctor_name = ?,
                appointment_date = ?,
                appointment_time = ?,
                reason = ?,
                status = ?
            WHERE id = ?
            """,
            (
                clean_patient,
                clean_email,
                clean_doctor,
                clean_date,
                clean_time,
                clean_reason,
                clean_status,
                appointment_id,
            ),
        )
        return cursor.rowcount > 0


def cancel_appointment(
    appointment_id: int,
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
) -> bool:
    """Mark an appointment as Cancelled without deleting the database record."""
    if not isinstance(appointment_id, int) or appointment_id <= 0:
        raise ValidationError("A valid appointment ID is required.")

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE appointments
            SET status = 'Cancelled'
            WHERE id = ?
            """,
            (appointment_id,),
        )
        return cursor.rowcount > 0


def get_dashboard_metrics(
    db_path: Union[str, Path] = DEFAULT_DB_PATH,
    reference_date: Optional[date] = None,
) -> Dict[str, Any]:
    """Compute summary counts for the clinic dashboard."""
    today_str = (reference_date or date.today()).isoformat()
    appointments = get_appointments(db_path=db_path)

    status_counts = {status: 0 for status in VALID_STATUSES}
    today_count = 0
    upcoming_count = 0

    for appt in appointments:
        status = appt["status"]
        if status in status_counts:
            status_counts[status] += 1

        if appt["appointment_date"] == today_str and status != "Cancelled":
            today_count += 1
        elif appt["appointment_date"] > today_str and status == "Scheduled":
            upcoming_count += 1

    return {
        "total": len(appointments),
        "today": today_count,
        "upcoming": upcoming_count,
        "status_counts": status_counts,
    }
