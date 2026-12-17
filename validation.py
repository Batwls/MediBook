"""Input validation rules for MediBook clinic appointments."""

from datetime import date, datetime
import re
from typing import Optional, Tuple, Union

VALID_STATUSES = ("Scheduled", "Completed", "Cancelled")

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ValidationError(ValueError):
    """Raised when appointment input fails validation rules."""


def parse_appointment_date(
    appointment_date: Union[str, date],
    reference_date: Optional[date] = None,
) -> str:
    """Validate and normalize an appointment date to YYYY-MM-DD.

    Rejects invalid date strings and dates in the past.
    """
    today = reference_date or date.today()

    if isinstance(appointment_date, datetime):
        parsed_date = appointment_date.date()
    elif isinstance(appointment_date, date):
        parsed_date = appointment_date
    elif isinstance(appointment_date, str):
        cleaned = appointment_date.strip()
        if not cleaned:
            raise ValidationError("Appointment date is required.")
        try:
            parsed_date = datetime.strptime(cleaned, "%Y-%m-%d").date()
        except ValueError as exc:
            raise ValidationError(
                "Appointment date must be in YYYY-MM-DD format."
            ) from exc
    else:
        raise ValidationError("Appointment date must be a valid date.")

    if parsed_date < today:
        raise ValidationError("Appointment date cannot be in the past.")

    return parsed_date.isoformat()


def parse_appointment_time(appointment_time: str) -> str:
    """Validate and normalize an appointment time to HH:MM (24-hour format)."""
    if not isinstance(appointment_time, str) or not appointment_time.strip():
        raise ValidationError("Appointment time is required.")

    cleaned = appointment_time.strip()
    try:
        parsed_time = datetime.strptime(cleaned, "%H:%M")
    except ValueError as exc:
        raise ValidationError(
            "Appointment time must be in HH:MM 24-hour format (e.g., 09:30)."
        ) from exc

    return parsed_time.strftime("%H:%M")


def validate_email(patient_email: Optional[str]) -> str:
    """Validate optional patient email address and return normalized text."""
    if patient_email is None:
        return ""

    cleaned = patient_email.strip()
    if not cleaned:
        return ""

    if not EMAIL_PATTERN.match(cleaned):
        raise ValidationError("Please enter a valid email address or leave it blank.")

    return cleaned


def validate_appointment_data(
    patient_name: str,
    doctor_name: str,
    appointment_date: Union[str, date],
    appointment_time: str,
    status: str = "Scheduled",
    patient_email: Optional[str] = "",
    reason: Optional[str] = "",
    reference_date: Optional[date] = None,
) -> Tuple[str, str, str, str, str, str, str]:
    """Validate all appointment fields and return normalized values.

    Returns:
        Tuple of (patient_name, patient_email, doctor_name,
        appointment_date_iso, appointment_time_hhmm, reason, status).
    """
    clean_patient = patient_name.strip() if isinstance(patient_name, str) else ""
    if not clean_patient:
        raise ValidationError("Patient name cannot be empty.")

    clean_doctor = doctor_name.strip() if isinstance(doctor_name, str) else ""
    if not clean_doctor:
        raise ValidationError("Doctor name cannot be empty.")

    clean_email = validate_email(patient_email)
    clean_date = parse_appointment_date(appointment_date, reference_date=reference_date)
    clean_time = parse_appointment_time(appointment_time)
    clean_reason = reason.strip() if isinstance(reason, str) else ""

    clean_status = status.strip() if isinstance(status, str) else ""
    if clean_status not in VALID_STATUSES:
        allowed = ", ".join(VALID_STATUSES)
        raise ValidationError(f"Appointment status must be one of: {allowed}.")

    return (
        clean_patient,
        clean_email,
        clean_doctor,
        clean_date,
        clean_time,
        clean_reason,
        clean_status,
    )
