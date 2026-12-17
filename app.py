"""MediBook — Clinic Appointment Management System (Streamlit UI)."""

from datetime import date, datetime, time, timedelta
import html
import pandas as pd
import streamlit as st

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
from validation import VALID_STATUSES, ValidationError

CLINIC_DOCTORS = [
    "Dr. Sarah Weber",
    "Dr. Lukas Meyer",
    "Dr. Amina Patel",
    "Dr. Jonas Richter",
]

st.set_page_config(
    page_title="MediBook — Clinic Appointment Management System",
    page_icon="🏥",
    layout="wide",
)

# Initialize SQLite database and fictional demo data on startup
init_db()


def apply_custom_styles() -> None:
    """Apply calm blue, white, and light grey clinic styling."""
    st.markdown(
        """
        <style>
            .medibook-header {
                background-color: #FFFFFF;
                border: 1px solid #DCE5ED;
                border-left: 6px solid #1E6091;
                border-radius: 8px;
                padding: 1.1rem 1.4rem;
                margin-bottom: 1.2rem;
            }
            .medibook-title {
                color: #1E6091;
                font-size: 1.75rem;
                font-weight: 700;
                margin: 0;
            }
            .medibook-subtitle {
                color: #4B5563;
                font-size: 0.95rem;
                margin-top: 0.2rem;
                margin-bottom: 0;
            }
            .metric-card {
                background-color: #FFFFFF;
                border: 1px solid #DCE5ED;
                border-radius: 8px;
                padding: 1rem 1.2rem;
            }
            .metric-label {
                color: #6B7280;
                font-size: 0.85rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.03em;
                margin-bottom: 0.3rem;
            }
            .metric-value {
                color: #1E6091;
                font-size: 1.85rem;
                font-weight: 700;
                margin: 0;
            }
            .status-card {
                background-color: #FFFFFF;
                border: 1px solid #DCE5ED;
                border-radius: 8px;
                padding: 0.9rem 1.1rem;
            }
            .detail-box {
                background-color: #FFFFFF;
                border: 1px solid #DCE5ED;
                border-radius: 8px;
                padding: 1rem 1.2rem;
                margin-bottom: 1rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    """Display the main application banner."""
    st.markdown(
        """
        <div class="medibook-header">
            <div class="medibook-title">MediBook</div>
            <p class="medibook-subtitle">Clinic Appointment Management System</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_appointments_dataframe(appointments: list) -> pd.DataFrame:
    """Convert appointment dictionaries into a display-ready DataFrame."""
    if not appointments:
        return pd.DataFrame(
            columns=[
                "ID",
                "Patient Name",
                "Doctor",
                "Date",
                "Time",
                "Status",
                "Reason",
                "Patient Email",
            ]
        )

    rows = [
        {
            "ID": appt["id"],
            "Patient Name": appt["patient_name"],
            "Doctor": appt["doctor_name"],
            "Date": appt["appointment_date"],
            "Time": appt["appointment_time"],
            "Status": appt["status"],
            "Reason": appt["reason"] or "—",
            "Patient Email": appt["patient_email"] or "—",
        }
        for appt in appointments
    ]
    return pd.DataFrame(rows)


def render_dashboard() -> None:
    """Render the clinic overview dashboard."""
    st.subheader("Clinic Overview")
    metrics = get_dashboard_metrics()
    status_counts = metrics["status_counts"]

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Total Appointments</div>
                <p class="metric-value">{metrics["total"]}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Today's Active Appointments</div>
                <p class="metric-value">{metrics["today"]}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Upcoming Scheduled</div>
                <p class="metric-value">{metrics["upcoming"]}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### Appointment Status Overview")
    s_col1, s_col2, s_col3 = st.columns(3)
    with s_col1:
        st.markdown(
            f"""
            <div class="status-card">
                <div class="metric-label">Scheduled</div>
                <p class="metric-value">{status_counts["Scheduled"]}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s_col2:
        st.markdown(
            f"""
            <div class="status-card">
                <div class="metric-label">Completed</div>
                <p class="metric-value">{status_counts["Completed"]}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s_col3:
        st.markdown(
            f"""
            <div class="status-card">
                <div class="metric-label">Cancelled</div>
                <p class="metric-value">{status_counts["Cancelled"]}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### Today's Appointments")
    today_appointments = get_appointments(filter_date=date.today())
    if today_appointments:
        df_today = format_appointments_dataframe(today_appointments)[
            ["ID", "Patient Name", "Doctor", "Time", "Status", "Reason"]
        ]
        st.dataframe(df_today, width="stretch", hide_index=True)
    else:
        st.info("No appointments are scheduled for today.")


def render_add_appointment() -> None:
    """Render the form to create a new patient appointment."""
    st.subheader("Add New Appointment")
    st.write("Enter the appointment details below. Fields marked with * are required.")

    with st.form("add_appointment_form", clear_on_submit=False):
        col1, col2 = st.columns(2)
        with col1:
            patient_name = st.text_input(
                "Patient Name *",
                placeholder="e.g., Clara Neumann",
            )
            patient_email = st.text_input(
                "Patient Email (optional)",
                placeholder="e.g., clara.neumann@example.com",
            )
            doctor_choice = st.selectbox(
                "Doctor Name *",
                options=["-- Select Doctor --"] + CLINIC_DOCTORS,
            )

        with col2:
            appointment_date = st.date_input(
                "Appointment Date *",
                value=date.today(),
            )
            appointment_time = st.time_input(
                "Appointment Time *",
                value=time(9, 0),
                step=timedelta(minutes=15),
            )
            status = st.selectbox(
                "Appointment Status",
                options=list(VALID_STATUSES),
                index=0,
            )

        reason = st.text_area(
            "Appointment Reason (optional)",
            placeholder="e.g., Routine health check-up",
            height=90,
        )

        submitted = st.form_submit_button("Save Appointment", type="primary")

        if submitted:
            selected_doctor = (
                "" if doctor_choice == "-- Select Doctor --" else doctor_choice
            )
            try:
                new_id = add_appointment(
                    patient_name=patient_name,
                    patient_email=patient_email,
                    doctor_name=selected_doctor,
                    appointment_date=appointment_date,
                    appointment_time=appointment_time.strftime("%H:%M"),
                    reason=reason,
                    status=status,
                )
                st.success(
                    f"Appointment #{new_id} for {patient_name.strip()} has been scheduled."
                )
            except (ValidationError, DoubleBookingError) as exc:
                st.error(str(exc))


def render_view_appointments() -> None:
    """Render the searchable and filterable appointments table."""
    st.subheader("View Appointments")

    filter_col1, filter_col2, filter_col3 = st.columns([1, 1, 1])
    with filter_col1:
        use_date_filter = st.checkbox("Filter by date", value=False)
    with filter_col2:
        selected_date = st.date_input(
            "Appointment Date",
            value=date.today(),
            disabled=not use_date_filter,
        )
    with filter_col3:
        selected_status = st.selectbox(
            "Filter by Status",
            options=["All"] + list(VALID_STATUSES),
        )

    appointments = get_appointments(
        filter_date=selected_date if use_date_filter else None,
        filter_status=selected_status,
    )

    if appointments:
        df = format_appointments_dataframe(appointments)
        st.dataframe(
            df[["ID", "Patient Name", "Doctor", "Date", "Time", "Status", "Reason"]],
            width="stretch",
            hide_index=True,
        )
        st.caption(f"Showing {len(appointments)} appointment(s).")
    else:
        st.info("No appointments match the selected filters.")


def render_edit_appointment() -> None:
    """Render the interface to update an existing appointment."""
    st.subheader("Edit Appointment")
    appointments = get_appointments()

    if not appointments:
        st.info("There are no appointments available to edit.")
        return

    option_labels = {
        appt["id"]: (
            f"#{appt['id']} — {appt['patient_name']} | "
            f"{appt['doctor_name']} | {appt['appointment_date']} {appt['appointment_time']} "
            f"({appt['status']})"
        )
        for appt in appointments
    }

    selected_id = st.selectbox(
        "Select an appointment to update",
        options=list(option_labels.keys()),
        format_func=lambda appt_id: option_labels[appt_id],
    )

    appointment = get_appointment_by_id(selected_id)
    if appointment is None:
        st.error("The selected appointment could not be found.")
        return

    doctor_options = list(CLINIC_DOCTORS)
    if appointment["doctor_name"] not in doctor_options:
        doctor_options.append(appointment["doctor_name"])

    current_date = datetime.strptime(appointment["appointment_date"], "%Y-%m-%d").date()
    current_time = datetime.strptime(appointment["appointment_time"], "%H:%M").time()

    with st.form(f"edit_appointment_form_{selected_id}"):
        col1, col2 = st.columns(2)
        with col1:
            patient_name = st.text_input(
                "Patient Name *",
                value=appointment["patient_name"],
            )
            patient_email = st.text_input(
                "Patient Email (optional)",
                value=appointment["patient_email"] or "",
            )
            doctor_name = st.selectbox(
                "Doctor Name *",
                options=doctor_options,
                index=doctor_options.index(appointment["doctor_name"]),
            )

        with col2:
            appointment_date = st.date_input(
                "Appointment Date *",
                value=current_date,
            )
            appointment_time = st.time_input(
                "Appointment Time *",
                value=current_time,
                step=timedelta(minutes=15),
            )
            status = st.selectbox(
                "Appointment Status",
                options=list(VALID_STATUSES),
                index=VALID_STATUSES.index(appointment["status"]),
            )

        reason = st.text_area(
            "Appointment Reason (optional)",
            value=appointment["reason"] or "",
            height=90,
        )

        submitted = st.form_submit_button("Update Appointment", type="primary")

        if submitted:
            try:
                updated = update_appointment(
                    appointment_id=selected_id,
                    patient_name=patient_name,
                    patient_email=patient_email,
                    doctor_name=doctor_name,
                    appointment_date=appointment_date,
                    appointment_time=appointment_time.strftime("%H:%M"),
                    reason=reason,
                    status=status,
                )
                if updated:
                    st.success(f"Appointment #{selected_id} has been updated.")
                else:
                    st.error("Unable to update the selected appointment.")
            except (ValidationError, DoubleBookingError) as exc:
                st.error(str(exc))


def render_cancel_appointment() -> None:
    """Render the interface to cancel an appointment without deleting it."""
    st.subheader("Cancel Appointment")
    st.write(
        "Cancelled appointments remain stored in the database with status set to 'Cancelled'."
    )

    if "cancel_success_msg" in st.session_state:
        st.success(st.session_state.pop("cancel_success_msg"))

    active_appointments = [
        appt for appt in get_appointments() if appt["status"] != "Cancelled"
    ]

    if active_appointments:
        option_labels = {
            appt["id"]: (
                f"#{appt['id']} — {appt['patient_name']} | "
                f"{appt['doctor_name']} | {appt['appointment_date']} {appt['appointment_time']} "
                f"({appt['status']})"
            )
            for appt in active_appointments
        }

        selected_id = st.selectbox(
            "Select an appointment to cancel",
            options=list(option_labels.keys()),
            format_func=lambda appt_id: option_labels[appt_id],
        )

        appt = get_appointment_by_id(selected_id)
        if appt:
            safe_patient = html.escape(appt["patient_name"])
            safe_doctor = html.escape(appt["doctor_name"])
            safe_date = html.escape(appt["appointment_date"])
            safe_time = html.escape(appt["appointment_time"])
            safe_status = html.escape(appt["status"])
            safe_reason = html.escape(appt["reason"] or "—")
            st.markdown(
                f"""
                <div class="detail-box">
                    <strong>Patient:</strong> {safe_patient}<br>
                    <strong>Doctor:</strong> {safe_doctor}<br>
                    <strong>Date &amp; Time:</strong> {safe_date} at {safe_time}<br>
                    <strong>Current Status:</strong> {safe_status}<br>
                    <strong>Reason:</strong> {safe_reason}
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("Cancel Appointment", type="primary"):
                try:
                    if cancel_appointment(selected_id):
                        st.session_state["cancel_success_msg"] = (
                            f"Appointment #{selected_id} has been marked as Cancelled."
                        )
                        st.rerun()
                    else:
                        st.error("Appointment could not be found.")
                except ValidationError as exc:
                    st.error(str(exc))
    else:
        st.info("There are no active appointments to cancel.")

    st.markdown("### Cancelled Appointments History")
    cancelled_appointments = get_appointments(filter_status="Cancelled")
    if cancelled_appointments:
        df_cancelled = format_appointments_dataframe(cancelled_appointments)[
            ["ID", "Patient Name", "Doctor", "Date", "Time", "Status"]
        ]
        st.dataframe(df_cancelled, width="stretch", hide_index=True)
    else:
        st.caption("No cancelled appointments recorded yet.")


def main() -> None:
    """Run the MediBook Streamlit application."""
    apply_custom_styles()
    render_header()

    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Select a section",
        options=[
            "Dashboard",
            "Add New Appointment",
            "View Appointments",
            "Edit Appointment",
            "Cancel Appointment",
        ],
    )

    st.sidebar.markdown("---")
    st.sidebar.info(
        "Academic demonstration only. All patient records are fictional."
    )

    if page == "Dashboard":
        render_dashboard()
    elif page == "Add New Appointment":
        render_add_appointment()
    elif page == "View Appointments":
        render_view_appointments()
    elif page == "Edit Appointment":
        render_edit_appointment()
    elif page == "Cancel Appointment":
        render_cancel_appointment()


if __name__ == "__main__":
    main()
