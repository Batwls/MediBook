"""Integration tests for MediBook SQLite database operations."""

from datetime import date, timedelta
from pathlib import Path

import pytest

from database import (
    DoubleBookingError,
    add_appointment,
    cancel_appointment,
    get_appointment_by_id,
    get_appointments,
    get_dashboard_metrics,
    init_db,
    update_appointment,
)
from validation import ValidationError


def test_add_and_retrieve_appointment(test_db: Path) -> None:
    """Adding a valid appointment stores it and allows retrieval by ID and list."""
    today = date.today()
    appt_id = add_appointment(
        patient_name="Max Mustermann",
        patient_email="max@example.com",
        doctor_name="Dr. Sarah Weber",
        appointment_date=today,
        appointment_time="09:00",
        reason="General check-up",
        status="Scheduled",
        db_path=test_db,
    )

    assert isinstance(appt_id, int)
    assert appt_id > 0

    stored = get_appointment_by_id(appt_id, db_path=test_db)
    assert stored is not None
    assert stored["patient_name"] == "Max Mustermann"
    assert stored["doctor_name"] == "Dr. Sarah Weber"
    assert stored["appointment_date"] == today.isoformat()
    assert stored["appointment_time"] == "09:00"
    assert stored["status"] == "Scheduled"

    all_appointments = get_appointments(db_path=test_db)
    assert len(all_appointments) == 1


def test_retrieve_appointments_with_date_and_status_filters(test_db: Path) -> None:
    """Filtering by date and status returns only matching appointments."""
    today = date.today()
    tomorrow = today + timedelta(days=1)

    add_appointment(
        patient_name="Patient One",
        doctor_name="Dr. Sarah Weber",
        appointment_date=today,
        appointment_time="09:00",
        status="Scheduled",
        db_path=test_db,
    )
    add_appointment(
        patient_name="Patient Two",
        doctor_name="Dr. Lukas Meyer",
        appointment_date=today,
        appointment_time="10:00",
        status="Completed",
        db_path=test_db,
    )
    add_appointment(
        patient_name="Patient Three",
        doctor_name="Dr. Amina Patel",
        appointment_date=tomorrow,
        appointment_time="11:00",
        status="Scheduled",
        db_path=test_db,
    )

    today_only = get_appointments(filter_date=today, db_path=test_db)
    assert len(today_only) == 2

    scheduled_today = get_appointments(
        filter_date=today,
        filter_status="Scheduled",
        db_path=test_db,
    )
    assert len(scheduled_today) == 1
    assert scheduled_today[0]["patient_name"] == "Patient One"


def test_update_appointment_changes_fields(test_db: Path) -> None:
    """Updating an existing appointment persists changes to doctor, date, time, and status."""
    today = date.today()
    tomorrow = today + timedelta(days=1)

    appt_id = add_appointment(
        patient_name="Anna Klein",
        doctor_name="Dr. Sarah Weber",
        appointment_date=today,
        appointment_time="09:30",
        status="Scheduled",
        db_path=test_db,
    )

    updated = update_appointment(
        appointment_id=appt_id,
        patient_name="Anna Klein",
        doctor_name="Dr. Lukas Meyer",
        appointment_date=tomorrow,
        appointment_time="14:15",
        status="Completed",
        patient_email="anna.klein@example.com",
        reason="Follow-up visit",
        db_path=test_db,
    )

    assert updated is True
    stored = get_appointment_by_id(appt_id, db_path=test_db)
    assert stored is not None
    assert stored["doctor_name"] == "Dr. Lukas Meyer"
    assert stored["appointment_date"] == tomorrow.isoformat()
    assert stored["appointment_time"] == "14:15"
    assert stored["status"] == "Completed"
    assert stored["reason"] == "Follow-up visit"


def test_cancel_appointment_preserves_record(test_db: Path) -> None:
    """Cancelling sets status to Cancelled without deleting the appointment record."""
    today = date.today()
    appt_id = add_appointment(
        patient_name="Paul Becker",
        doctor_name="Dr. Amina Patel",
        appointment_date=today,
        appointment_time="13:00",
        db_path=test_db,
    )

    cancelled = cancel_appointment(appt_id, db_path=test_db)
    assert cancelled is True

    stored = get_appointment_by_id(appt_id, db_path=test_db)
    assert stored is not None
    assert stored["status"] == "Cancelled"
    assert len(get_appointments(db_path=test_db)) == 1


def test_reject_invalid_appointment_data_in_database_layer(test_db: Path) -> None:
    """Invalid appointment data should raise ValidationError and not be saved."""
    yesterday = date.today() - timedelta(days=1)

    with pytest.raises(ValidationError):
        add_appointment(
            patient_name="",
            doctor_name="Dr. Sarah Weber",
            appointment_date=date.today(),
            appointment_time="10:00",
            db_path=test_db,
        )

    with pytest.raises(ValidationError):
        add_appointment(
            patient_name="Laura Vogel",
            doctor_name="Dr. Sarah Weber",
            appointment_date=yesterday,
            appointment_time="10:00",
            db_path=test_db,
        )

    assert get_appointments(db_path=test_db) == []


def test_prevent_double_booking_same_doctor_same_slot(test_db: Path) -> None:
    """Booking the same doctor at the same date and time must be prevented."""
    today = date.today()
    first_id = add_appointment(
        patient_name="Patient A",
        doctor_name="Dr. Sarah Weber",
        appointment_date=today,
        appointment_time="10:30",
        db_path=test_db,
    )

    with pytest.raises(DoubleBookingError):
        add_appointment(
            patient_name="Patient B",
            doctor_name="Dr. Sarah Weber",
            appointment_date=today,
            appointment_time="10:30",
            db_path=test_db,
        )

    # A different doctor at the same date and time is allowed
    second_id = add_appointment(
        patient_name="Patient B",
        doctor_name="Dr. Lukas Meyer",
        appointment_date=today,
        appointment_time="10:30",
        db_path=test_db,
    )
    assert second_id != first_id

    # Updating the second appointment to the first doctor's slot must fail
    with pytest.raises(DoubleBookingError):
        update_appointment(
            appointment_id=second_id,
            patient_name="Patient B",
            doctor_name="Dr. Sarah Weber",
            appointment_date=today,
            appointment_time="10:30",
            status="Scheduled",
            db_path=test_db,
        )

    # Cancelling the first appointment frees the slot for re-booking
    cancel_appointment(first_id, db_path=test_db)
    rebooked_id = add_appointment(
        patient_name="Patient C",
        doctor_name="Dr. Sarah Weber",
        appointment_date=today,
        appointment_time="10:30",
        db_path=test_db,
    )
    assert rebooked_id > second_id


def test_init_db_does_not_duplicate_sample_data(tmp_path: Path) -> None:
    """Calling init_db multiple times must seed fictional demo data only once."""
    demo_db = tmp_path / "demo_medibook.db"
    init_db(db_path=demo_db, seed_sample_data=True)
    first_count = len(get_appointments(db_path=demo_db))

    init_db(db_path=demo_db, seed_sample_data=True)
    second_count = len(get_appointments(db_path=demo_db))

    assert first_count > 0
    assert second_count == first_count


def test_dashboard_metrics_counts(test_db: Path) -> None:
    """Dashboard metrics should accurately summarize total, today, upcoming, and statuses."""
    today = date.today()
    tomorrow = today + timedelta(days=1)

    add_appointment(
        patient_name="Today Scheduled",
        doctor_name="Dr. Sarah Weber",
        appointment_date=today,
        appointment_time="09:00",
        status="Scheduled",
        db_path=test_db,
    )
    add_appointment(
        patient_name="Today Completed",
        doctor_name="Dr. Lukas Meyer",
        appointment_date=today,
        appointment_time="10:00",
        status="Completed",
        db_path=test_db,
    )
    add_appointment(
        patient_name="Future Scheduled",
        doctor_name="Dr. Amina Patel",
        appointment_date=tomorrow,
        appointment_time="11:00",
        status="Scheduled",
        db_path=test_db,
    )
    cancelled_id = add_appointment(
        patient_name="Future Cancelled",
        doctor_name="Dr. Jonas Richter",
        appointment_date=tomorrow,
        appointment_time="12:00",
        status="Scheduled",
        db_path=test_db,
    )
    cancel_appointment(cancelled_id, db_path=test_db)

    metrics = get_dashboard_metrics(db_path=test_db, reference_date=today)
    assert metrics["total"] == 4
    assert metrics["today"] == 2
    assert metrics["upcoming"] == 1
    assert metrics["status_counts"] == {
        "Scheduled": 2,
        "Completed": 1,
        "Cancelled": 1,
    }
