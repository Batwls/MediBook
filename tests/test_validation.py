"""Unit tests for MediBook appointment input validation rules."""

from datetime import date, timedelta

import pytest

from validation import ValidationError, validate_appointment_data


def test_validate_valid_appointment_data_normalizes_whitespace() -> None:
    """Valid input should pass and have surrounding whitespace trimmed."""
    today = date(2026, 12, 17)
    result = validate_appointment_data(
        patient_name="  Clara Neumann  ",
        doctor_name="  Dr. Sarah Weber  ",
        appointment_date=date(2026, 12, 20),
        appointment_time="09:30",
        status="Scheduled",
        patient_email="  clara.neumann@example.com  ",
        reason="  Annual check-up  ",
        reference_date=today,
    )

    assert result == (
        "Clara Neumann",
        "clara.neumann@example.com",
        "Dr. Sarah Weber",
        "2026-12-20",
        "09:30",
        "Annual check-up",
        "Scheduled",
    )


def test_validate_rejects_empty_patient_name() -> None:
    """Empty or whitespace-only patient names must be rejected."""
    today = date(2026, 12, 17)
    with pytest.raises(ValidationError, match="Patient name"):
        validate_appointment_data(
            patient_name="   ",
            doctor_name="Dr. Sarah Weber",
            appointment_date=today,
            appointment_time="10:00",
            reference_date=today,
        )


def test_validate_rejects_empty_doctor_name() -> None:
    """Empty or whitespace-only doctor names must be rejected."""
    today = date(2026, 12, 17)
    with pytest.raises(ValidationError, match="Doctor name"):
        validate_appointment_data(
            patient_name="Clara Neumann",
            doctor_name="",
            appointment_date=today,
            appointment_time="10:00",
            reference_date=today,
        )


def test_validate_rejects_past_appointment_date() -> None:
    """Appointments scheduled before today must be rejected."""
    today = date(2026, 12, 17)
    yesterday = today - timedelta(days=1)

    with pytest.raises(ValidationError, match="past"):
        validate_appointment_data(
            patient_name="Clara Neumann",
            doctor_name="Dr. Sarah Weber",
            appointment_date=yesterday,
            appointment_time="10:00",
            reference_date=today,
        )


def test_validate_allows_optional_blank_email_and_rejects_invalid_email() -> None:
    """Blank email is valid, while malformed email addresses are rejected."""
    today = date(2026, 12, 17)

    result = validate_appointment_data(
        patient_name="Clara Neumann",
        doctor_name="Dr. Sarah Weber",
        appointment_date=today,
        appointment_time="11:00",
        patient_email="",
        reference_date=today,
    )
    assert result[1] == ""

    with pytest.raises(ValidationError, match="email"):
        validate_appointment_data(
            patient_name="Clara Neumann",
            doctor_name="Dr. Sarah Weber",
            appointment_date=today,
            appointment_time="11:00",
            patient_email="not-an-email",
            reference_date=today,
        )


def test_validate_rejects_invalid_time_and_status() -> None:
    """Invalid time formats and unsupported status values must be rejected."""
    today = date(2026, 12, 17)

    with pytest.raises(ValidationError, match="HH:MM"):
        validate_appointment_data(
            patient_name="Clara Neumann",
            doctor_name="Dr. Sarah Weber",
            appointment_date=today,
            appointment_time="25:99",
            reference_date=today,
        )

    with pytest.raises(ValidationError, match="status"):
        validate_appointment_data(
            patient_name="Clara Neumann",
            doctor_name="Dr. Sarah Weber",
            appointment_date=today,
            appointment_time="10:00",
            status="Unknown",
            reference_date=today,
        )
