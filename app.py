"""MediBook — Clinic Appointment Management System (Streamlit UI)."""

from datetime import date, datetime, time, timedelta
import html
from typing import Dict, List, Tuple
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

NAV_ITEMS: List[Tuple[str, str]] = [
    ("Dashboard", ":material/space_dashboard:"),
    ("Add New Appointment", ":material/event_available:"),
    ("View Appointments", ":material/view_list:"),
    ("Edit Appointment", ":material/edit_calendar:"),
    ("Cancel Appointment", ":material/event_busy:"),
]

st.set_page_config(
    page_title="MediBook — Clinic Appointment Management System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize SQLite database and fictional demo data on startup
init_db()


def apply_custom_styles() -> None:
    """Apply minimalist German clinical SaaS styling (deep navy, soft teal, white, light grey)."""
    st.markdown(
        """
        <style>
            :root {
                --mb-navy: #0F2D4A;
                --mb-navy-hover: #173F66;
                --mb-teal: #0D9488;
                --mb-teal-soft: #F0FDFA;
                --mb-bg: #F7F9FB;
                --mb-surface: #FFFFFF;
                --mb-border: #E2E8F0;
                --mb-text: #0F172A;
                --mb-muted: #64748B;
            }

            /* Main canvas & container spacing */
            .stApp {
                background-color: var(--mb-bg);
                color: var(--mb-text);
            }
            body {
                font-family: "Inter", "Segoe UI", sans-serif;
                color: var(--mb-text);
            }
            [data-testid="stMainBlockContainer"] {
                max-width: 1180px;
                padding-top: 1.5rem;
                padding-bottom: 3rem;
            }
            [data-testid="stWidgetLabel"] {
                color: #334155;
                font-size: 0.84rem;
                font-weight: 500;
                line-height: 1.35;
            }
            [data-baseweb="input"] > div,
            [data-baseweb="select"] > div,
            [data-baseweb="textarea"] {
                border-color: var(--mb-border);
                border-radius: 6px;
            }
            [data-baseweb="input"]:focus-within,
            [data-baseweb="select"]:focus-within,
            [data-baseweb="textarea"]:focus-within {
                border-color: var(--mb-teal);
                box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.12);
            }
            [data-testid="stAlert"] {
                border-radius: 6px;
                box-shadow: none;
            }

            /* Clean clinical sidebar */
            [data-testid="stSidebar"] {
                background-color: var(--mb-surface);
                border-right: 1px solid var(--mb-border);
            }
            [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
                padding-top: 1.25rem;
            }

            /* Sidebar brand block */
            .mb-brand {
                display: flex;
                align-items: center;
                gap: 0.7rem;
                padding: 0.25rem 0.25rem 1rem 0.25rem;
                margin-bottom: 0.75rem;
                border-bottom: 1px solid var(--mb-border);
            }
            .mb-brand-mark {
                width: 34px;
                height: 34px;
                border-radius: 6px;
                background-color: #EEF4FA;
                border: 1px solid #D5E3F0;
                display: flex;
                align-items: center;
                justify-content: center;
                flex-shrink: 0;
            }
            .mb-brand-name {
                font-size: 1.125rem;
                font-weight: 700;
                color: var(--mb-navy);
                letter-spacing: -0.01em;
                line-height: 1.2;
            }
            .mb-brand-sub {
                font-size: 0.75rem;
                color: var(--mb-muted);
                line-height: 1.2;
            }
            .mb-nav-label {
                font-size: 0.6875rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: var(--mb-muted);
                margin: 0.4rem 0 0.45rem 0.2rem;
            }

            /* Sidebar navigation buttons */
            [data-testid="stSidebar"] .stButton > button {
                justify-content: flex-start;
                border-radius: 6px;
                padding: 0.5rem 0.75rem;
                font-size: 0.875rem;
                font-weight: 500;
                box-shadow: none;
                transition: background-color 0.12s ease, border-color 0.12s ease;
            }
            [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
                background-color: transparent;
                border: 1px solid transparent;
                color: #334155;
            }
            [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
                background-color: #F1F5F9;
                border-color: #E2E8F0;
                color: var(--mb-navy);
            }
            [data-testid="stSidebar"] .stButton > button[kind="primary"] {
                background-color: #EDF4FA;
                border: 1px solid #CBDCEB;
                border-left: 3px solid var(--mb-teal);
                color: var(--mb-navy);
                font-weight: 600;
            }
            [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
                background-color: #E3EEF8;
                color: var(--mb-navy);
            }

            .mb-sidebar-note {
                margin-top: 1.25rem;
                padding: 0.75rem 0.85rem;
                background-color: #F8FAFC;
                border: 1px solid var(--mb-border);
                border-radius: 6px;
                font-size: 0.75rem;
                line-height: 1.45;
                color: #475569;
            }
            .mb-sidebar-note strong {
                display: block;
                color: var(--mb-navy);
                margin-bottom: 0.15rem;
                font-size: 0.75rem;
            }

            /* Top clinical header */
            .mb-topbar {
                background-color: var(--mb-surface);
                border: 1px solid var(--mb-border);
                border-top: 3px solid var(--mb-navy);
                border-radius: 6px;
                padding: 1rem 1.35rem;
                margin-bottom: 1.35rem;
                box-shadow: 0 1px 2px rgba(15, 45, 74, 0.04);
                display: flex;
                align-items: center;
                justify-content: space-between;
                flex-wrap: wrap;
                gap: 0.75rem;
            }
            .mb-topbar-left {
                display: flex;
                flex-direction: column;
                gap: 0.15rem;
            }
            .mb-topbar-title {
                font-size: 1.375rem;
                font-weight: 700;
                color: var(--mb-navy);
                letter-spacing: -0.015em;
                line-height: 1.2;
            }
            .mb-topbar-subtitle {
                font-size: 0.85rem;
                color: var(--mb-muted);
            }
            .mb-topbar-meta {
                display: flex;
                align-items: center;
                gap: 0.5rem;
                flex-wrap: wrap;
            }
            .mb-meta-pill {
                display: inline-flex;
                align-items: center;
                gap: 0.35rem;
                padding: 0.3rem 0.65rem;
                border-radius: 5px;
                font-size: 0.78rem;
                font-weight: 500;
                background-color: #F8FAFC;
                border: 1px solid var(--mb-border);
                color: #334155;
            }
            .mb-meta-pill-accent {
                background-color: var(--mb-teal-soft);
                border-color: #CCFBF1;
                color: #0F766E;
            }
            .mb-dot-teal {
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background-color: var(--mb-teal);
                display: inline-block;
            }

            /* Page section heading */
            .mb-section-head {
                margin-bottom: 1rem;
            }
            .mb-section-title {
                font-size: 1.15rem;
                font-weight: 650;
                color: var(--mb-navy);
                letter-spacing: -0.01em;
                margin-bottom: 0.15rem;
            }
            .mb-section-desc {
                font-size: 0.85rem;
                color: var(--mb-muted);
            }

            /* KPI Cards */
            .mb-kpi-card {
                background-color: var(--mb-surface);
                border: 1px solid var(--mb-border);
                border-radius: 6px;
                padding: 1rem 1.15rem;
                box-shadow: 0 1px 2px rgba(15, 45, 74, 0.04);
                height: 100%;
            }
            .mb-kpi-top {
                display: flex;
                align-items: center;
                justify-content: space-between;
                margin-bottom: 0.5rem;
            }
            .mb-kpi-label {
                font-size: 0.72rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: var(--mb-muted);
            }
            .mb-kpi-icon {
                width: 26px;
                height: 26px;
                border-radius: 5px;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                background-color: #F1F5F9;
                color: var(--mb-navy);
            }
            .mb-kpi-icon-teal {
                background-color: var(--mb-teal-soft);
                color: #0F766E;
            }
            .mb-kpi-value {
                font-size: 1.75rem;
                font-weight: 700;
                color: var(--mb-navy);
                font-variant-numeric: tabular-nums;
                line-height: 1.15;
                margin-bottom: 0.25rem;
            }
            .mb-kpi-foot {
                font-size: 0.76rem;
                color: var(--mb-muted);
            }

            /* Status summary panel */
            .mb-panel {
                background-color: var(--mb-surface);
                border: 1px solid var(--mb-border);
                border-radius: 6px;
                padding: 1.05rem 1.2rem;
                box-shadow: 0 1px 2px rgba(15, 45, 74, 0.04);
                margin-top: 1rem;
                margin-bottom: 1rem;
            }
            .mb-panel-header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                flex-wrap: wrap;
                gap: 0.5rem;
                margin-bottom: 0.85rem;
            }
            .mb-panel-title {
                font-size: 0.95rem;
                font-weight: 600;
                color: var(--mb-navy);
            }
            .mb-panel-meta {
                font-size: 0.78rem;
                color: var(--mb-muted);
            }
            .mb-status-chart {
                display: grid;
                gap: 0.8rem;
                max-width: 860px;
            }
            .mb-status-row {
                display: grid;
                grid-template-columns: 6.5rem minmax(0, 1fr) 2.25rem;
                align-items: center;
                gap: 0.75rem;
            }
            .mb-status-label {
                font-size: 0.82rem;
                font-weight: 500;
                color: #334155;
            }
            .mb-status-count {
                font-size: 1.15rem;
                font-weight: 700;
                color: var(--mb-navy);
                font-variant-numeric: tabular-nums;
                text-align: right;
            }
            .mb-bar-track {
                width: 100%;
                height: 9px;
                background-color: #E2E8F0;
                border-radius: 999px;
                overflow: hidden;
            }
            .mb-status-bar {
                height: 100%;
                border-radius: inherit;
                transition: width 0.2s ease;
            }

            /* Status badges */
            .mb-badge {
                display: inline-flex;
                align-items: center;
                gap: 0.38rem;
                padding: 0.2rem 0.58rem;
                border-radius: 999px;
                font-size: 0.75rem;
                font-weight: 600;
                line-height: 1.3;
                white-space: nowrap;
            }
            .mb-badge-dot {
                width: 6px;
                height: 6px;
                border-radius: 50%;
                display: inline-block;
            }
            .mb-badge-scheduled {
                background-color: #F0FDFA;
                color: #0F766E;
                border: 1px solid #CCFBF1;
            }
            .mb-badge-scheduled .mb-badge-dot {
                background-color: #0D9488;
            }
            .mb-badge-completed {
                background-color: #EFF6FF;
                color: #1E40AF;
                border: 1px solid #DBEAFE;
            }
            .mb-badge-completed .mb-badge-dot {
                background-color: #2563EB;
            }
            .mb-badge-cancelled {
                background-color: #FEF2F2;
                color: #991B1B;
                border: 1px solid #FECACA;
            }
            .mb-badge-cancelled .mb-badge-dot {
                background-color: #DC2626;
            }

            /* Clinical data table */
            .mb-table-wrap {
                background-color: var(--mb-surface);
                border: 1px solid var(--mb-border);
                border-radius: 6px;
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
                overscroll-behavior-x: contain;
                box-shadow: 0 1px 2px rgba(15, 45, 74, 0.04);
            }
            .mb-table {
                width: 100%;
                border-collapse: collapse;
                font-size: 0.86rem;
                text-align: left;
            }
            .mb-table thead th {
                background-color: #F8FAFC;
                color: #475569;
                font-size: 0.72rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                padding: 0.7rem 0.9rem;
                border-bottom: 1px solid var(--mb-border);
                white-space: nowrap;
            }
            .mb-table tbody td {
                padding: 0.82rem 0.9rem;
                border-bottom: 1px solid #F1F5F9;
                color: #1E293B;
                vertical-align: middle;
            }
            .mb-table tbody tr:last-child td {
                border-bottom: none;
            }
            .mb-table tbody tr:hover {
                background-color: #F8FAFC;
            }
            .mb-row-actions {
                display: flex;
                align-items: center;
                gap: 0.4rem;
                white-space: nowrap;
            }
            .mb-row-action {
                display: inline-flex;
                align-items: center;
                justify-content: center;
                min-height: 1.8rem;
                padding: 0.25rem 0.55rem;
                border: 1px solid var(--mb-border);
                border-radius: 5px;
                background-color: var(--mb-surface);
                color: var(--mb-navy);
                font-size: 0.75rem;
                font-weight: 600;
                text-decoration: none;
                transition: background-color 0.12s ease, border-color 0.12s ease;
            }
            .mb-row-action:hover {
                background-color: #F1F5F9;
                border-color: #CBD5E1;
                color: var(--mb-navy);
                text-decoration: none;
            }
            .mb-row-action:focus-visible {
                outline: 2px solid var(--mb-teal);
                outline-offset: 2px;
            }
            .mb-row-action-cancel {
                color: #991B1B;
            }
            .mb-row-action-cancel:hover {
                background-color: #FEF2F2;
                border-color: #FECACA;
                color: #991B1B;
            }
            .mb-mono {
                font-variant-numeric: tabular-nums;
                color: #334155;
                white-space: nowrap;
            }
            .mb-patient-cell {
                font-weight: 600;
                color: var(--mb-navy);
            }
            .mb-muted-cell {
                color: var(--mb-muted);
            }

            /* Forms & interactive surfaces */
            [data-testid="stForm"] {
                background-color: var(--mb-surface);
                border: 1px solid var(--mb-border);
                border-radius: 6px;
                padding: 1.35rem 1.45rem;
                box-shadow: 0 1px 2px rgba(15, 45, 74, 0.04);
            }
            [data-testid="stForm"] [data-testid="stWidgetLabel"] {
                margin-bottom: 0.35rem;
            }
            .mb-form-group-title {
                font-size: 0.75rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: var(--mb-navy);
                padding-bottom: 0.35rem;
                margin-bottom: 0.65rem;
                border-bottom: 1px solid #EEF2F6;
            }

            /* Primary & secondary buttons in main area */
            [data-testid="stMain"] button[kind="primary"],
            [data-testid="stFormSubmitButton"] button[kind="primary"] {
                background-color: var(--mb-navy);
                border-color: var(--mb-navy);
                color: #FFFFFF;
                border-radius: 6px;
                font-weight: 600;
                padding: 0.45rem 1.15rem;
            }
            [data-testid="stMain"] button[kind="primary"]:hover,
            [data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
                background-color: var(--mb-navy-hover);
                border-color: var(--mb-navy-hover);
            }
            [data-testid="stMain"] button[kind="secondary"] {
                border-radius: 6px;
                border-color: var(--mb-border);
                color: var(--mb-navy);
                background-color: var(--mb-surface);
                font-weight: 500;
            }
            [data-testid="stMain"] button {
                min-height: 2.5rem;
                font-size: 0.88rem;
                transition: background-color 0.12s ease, border-color 0.12s ease;
            }

            /* Detail summary card (Edit / Cancel) */
            .mb-detail-card {
                background-color: var(--mb-surface);
                border: 1px solid var(--mb-border);
                border-left: 3px solid var(--mb-teal);
                border-radius: 6px;
                padding: 1rem 1.2rem;
                margin: 0.75rem 0 1rem 0;
                box-shadow: 0 1px 2px rgba(15, 45, 74, 0.04);
            }
            .mb-detail-grid {
                display: grid;
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 0.65rem 1.25rem;
            }
            .mb-detail-label {
                font-size: 0.7rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: var(--mb-muted);
                margin-bottom: 0.15rem;
            }
            .mb-detail-val {
                font-size: 0.9rem;
                font-weight: 500;
                color: var(--mb-text);
            }

            /* Responsive adjustments */
            @media (max-width: 768px) {
                [data-testid="stMainBlockContainer"] {
                    padding-top: 1rem;
                    padding-left: 0.85rem;
                    padding-right: 0.85rem;
                }
                .mb-topbar {
                    padding: 0.85rem 1rem;
                }
                .mb-status-row {
                    grid-template-columns: 5.25rem minmax(0, 1fr) 1.8rem;
                    gap: 0.5rem;
                }
                .mb-status-count {
                    font-size: 1rem;
                }
                [data-testid="stForm"] {
                    padding: 1rem;
                }
                .mb-table tbody td {
                    padding: 0.72rem 0.75rem;
                }
                .mb-row-actions {
                    gap: 0.3rem;
                }
                .mb-row-action {
                    padding: 0.25rem 0.45rem;
                }
                .mb-detail-grid {
                    grid-template-columns: 1fr;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> str:
    """Render clinical brand header, icon navigation, and demo disclaimer in sidebar."""
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Dashboard"

    with st.sidebar:
        st.markdown(
            '<div class="mb-brand">'
            '<div class="mb-brand-mark">'
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="3" y="3" width="18" height="18" rx="4" stroke="#0F2D4A" stroke-width="2"/>'
            '<path d="M12 7.5V16.5M7.5 12H16.5" stroke="#0D9488" stroke-width="2.2" stroke-linecap="round"/>'
            "</svg>"
            "</div>"
            "<div>"
            '<div class="mb-brand-name">MediBook</div>'
            '<div class="mb-brand-sub">Clinic Reception</div>'
            "</div>"
            "</div>"
            '<div class="mb-nav-label">Navigation</div>',
            unsafe_allow_html=True,
        )

        active_page = st.session_state["current_page"]
        for label, icon in NAV_ITEMS:
            is_active = active_page == label
            if st.button(
                label,
                key=f"nav_{label}",
                icon=icon,
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                if not is_active:
                    st.session_state["current_page"] = label
                    st.rerun()

        st.markdown(
            '<div class="mb-sidebar-note">'
            "<strong>Academic Demo Environment</strong>"
            "Uses fictional patient data only. Do not store real patient records."
            "</div>",
            unsafe_allow_html=True,
        )

    return st.session_state["current_page"]


def render_header(current_page: str) -> None:
    """Display the top clinical SaaS header bar."""
    today_label = date.today().strftime("%a, %d %b %Y")
    safe_page = html.escape(current_page)
    st.markdown(
        '<div class="mb-topbar">'
        '<div class="mb-topbar-left">'
        '<div class="mb-topbar-title">MediBook</div>'
        '<div class="mb-topbar-subtitle">Clinic Appointment Management System</div>'
        "</div>"
        '<div class="mb-topbar-meta">'
        '<span class="mb-meta-pill mb-meta-pill-accent">'
        '<span class="mb-dot-teal"></span>'
        f"{safe_page}"
        "</span>"
        f'<span class="mb-meta-pill">{today_label}</span>'
        "</div>"
        "</div>",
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


def status_badge_html(status: str) -> str:
    """Return an escaped HTML status badge pill for Scheduled, Completed, or Cancelled."""
    css_map: Dict[str, str] = {
        "Scheduled": "mb-badge mb-badge-scheduled",
        "Completed": "mb-badge mb-badge-completed",
        "Cancelled": "mb-badge mb-badge-cancelled",
    }
    badge_class = css_map.get(status, "mb-badge")
    safe_status = html.escape(status)
    return f'<span class="{badge_class}"><span class="mb-badge-dot"></span>{safe_status}</span>'


def render_appointments_table(appointments: list, columns: List[str]) -> None:
    """Render a responsive appointment table with status badges and row actions."""
    header_cells = "".join(
        f"<th>{html.escape(col)}</th>" for col in [*columns, "Actions"]
    )

    body_rows: List[str] = []
    for appt in appointments:
        cells: List[str] = []
        for col in columns:
            if col == "ID":
                cells.append(f'<td class="mb-mono">#{appt["id"]}</td>')
            elif col == "Patient Name":
                cells.append(
                    f'<td class="mb-patient-cell">{html.escape(appt["patient_name"])}</td>'
                )
            elif col == "Doctor":
                cells.append(f"<td>{html.escape(appt['doctor_name'])}</td>")
            elif col == "Date":
                cells.append(f'<td class="mb-mono">{html.escape(appt["appointment_date"])}</td>')
            elif col == "Time":
                cells.append(f'<td class="mb-mono">{html.escape(appt["appointment_time"])}</td>')
            elif col == "Status":
                cells.append(f"<td>{status_badge_html(appt['status'])}</td>")
            elif col == "Reason":
                reason_text = appt["reason"] or "—"
                cls = "" if appt["reason"] else ' class="mb-muted-cell"'
                cells.append(f"<td{cls}>{html.escape(reason_text)}</td>")
            elif col == "Patient Email":
                email_text = appt["patient_email"] or "—"
                cls = "" if appt["patient_email"] else ' class="mb-muted-cell"'
                cells.append(f"<td{cls}>{html.escape(email_text)}</td>")
        appointment_id = appt["id"]
        row_actions = [
            f'<a class="mb-row-action" href="?mb_action=edit&amp;appointment_id={appointment_id}" '
            f'aria-label="Edit appointment #{appointment_id}">Edit</a>'
        ]
        if appt["status"] != "Cancelled":
            row_actions.append(
                f'<a class="mb-row-action mb-row-action-cancel" '
                f'href="?mb_action=cancel&amp;appointment_id={appointment_id}" '
                f'aria-label="Cancel appointment #{appointment_id}">Cancel</a>'
            )
        cells.append(f'<td><div class="mb-row-actions">{"".join(row_actions)}</div></td>')
        body_rows.append(f"<tr>{''.join(cells)}</tr>")

    table_html = (
        '<div class="mb-table-wrap">'
        '<table class="mb-table">'
        f"<thead><tr>{header_cells}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody>"
        "</table>"
        "</div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def _kpi_card_html(
    label: str,
    value: int,
    footnote: str,
    icon_svg: str,
    teal_accent: bool = False,
) -> str:
    """Build HTML for a clinical KPI summary card."""
    icon_cls = "mb-kpi-icon mb-kpi-icon-teal" if teal_accent else "mb-kpi-icon"
    return (
        '<div class="mb-kpi-card">'
        '<div class="mb-kpi-top">'
        f'<span class="mb-kpi-label">{html.escape(label)}</span>'
        f'<span class="{icon_cls}">{icon_svg}</span>'
        "</div>"
        f'<div class="mb-kpi-value">{value}</div>'
        f'<div class="mb-kpi-foot">{html.escape(footnote)}</div>'
        "</div>"
    )


def render_dashboard() -> None:
    """Render the clinic overview dashboard."""
    st.markdown(
        '<div class="mb-section-head">'
        '<div class="mb-section-title">Practice Overview</div>'
        '<div class="mb-section-desc">Daily schedule summary and appointment distribution across the clinic.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    metrics = get_dashboard_metrics()
    status_counts = metrics["status_counts"]

    icon_calendar = (
        '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/>'
        '<line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>'
    )
    icon_clock = (
        '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/></svg>'
    )
    icon_upcoming = (
        '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="9 18 15 12 9 6"/></svg>'
    )
    icon_check = (
        '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="20 6 9 17 4 12"/></svg>'
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            _kpi_card_html(
                "Total Appointments",
                metrics["total"],
                "All recorded clinic bookings",
                icon_calendar,
            ),
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            _kpi_card_html(
                "Today's Active",
                metrics["today"],
                "Scheduled & completed today",
                icon_clock,
                teal_accent=True,
            ),
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            _kpi_card_html(
                "Upcoming Scheduled",
                metrics["upcoming"],
                "Confirmed future visits",
                icon_upcoming,
            ),
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            _kpi_card_html(
                "Open Queue",
                status_counts["Scheduled"],
                "Appointments awaiting visit",
                icon_check,
                teal_accent=True,
            ),
            unsafe_allow_html=True,
        )

    total = max(metrics["total"], 1)
    status_colors = {
        "Scheduled": "#0D9488",
        "Completed": "#2563EB",
        "Cancelled": "#DC2626",
    }
    chart_rows = []
    for status, count in status_counts.items():
        percentage = (count / total) * 100
        chart_rows.append(
            '<div class="mb-status-row">'
            f'<span class="mb-status-label">{html.escape(status)}</span>'
            '<div class="mb-bar-track">'
            f'<div class="mb-status-bar" style="width:{percentage:.1f}%;'
            f'background-color:{status_colors[status]}"></div>'
            "</div>"
            f'<span class="mb-status-count">{count}</span>'
            "</div>"
        )

    st.markdown(
        '<div class="mb-panel">'
        '<div class="mb-panel-header">'
        '<span class="mb-panel-title">Appointment Status Summary</span>'
        f'<span class="mb-panel-meta">{metrics["total"]} total record(s)</span>'
        "</div>"
        f'<div class="mb-status-chart">{"".join(chart_rows)}</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    today_appointments = get_appointments(filter_date=date.today())
    st.markdown(
        '<div class="mb-panel-header" style="margin-top:0.5rem; margin-bottom:0.65rem;">'
        '<span class="mb-panel-title">Today\'s Appointments</span>'
        f'<span class="mb-panel-meta">{date.today().isoformat()} · {len(today_appointments)} appointment(s)</span>'
        "</div>",
        unsafe_allow_html=True,
    )

    if today_appointments:
        render_appointments_table(
            today_appointments,
            columns=["ID", "Patient Name", "Doctor", "Time", "Status", "Reason"],
        )
    else:
        st.info("No appointments are scheduled for today.")


def render_add_appointment() -> None:
    """Render the form to create a new patient appointment."""
    st.markdown(
        '<div class="mb-section-head">'
        '<div class="mb-section-title">Add New Appointment</div>'
        '<div class="mb-section-desc">Schedule a patient visit. Fields marked with * are required; doctor double-booking is blocked automatically.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    with st.form("add_appointment_form", clear_on_submit=False):
        col1, col2 = st.columns(2, gap="large")
        with col1:
            st.markdown(
                '<div class="mb-form-group-title">Patient Details</div>',
                unsafe_allow_html=True,
            )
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
            st.markdown(
                '<div class="mb-form-group-title">Schedule & Status</div>',
                unsafe_allow_html=True,
            )
            appointment_date = st.date_input(
                "Appointment Date *",
                value=date.today(),
                format="YYYY-MM-DD",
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
            placeholder="e.g., Routine health check-up or follow-up consultation",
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
    st.markdown(
        '<div class="mb-section-head">'
        '<div class="mb-section-title">View Appointments</div>'
        '<div class="mb-section-desc">Search by patient or doctor, or filter by appointment date and status.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        search_query = st.text_input(
            "Search by patient or doctor",
            placeholder="Enter a patient or doctor name",
            key="appointment_search",
        )
        filter_col1, filter_col2, filter_col3 = st.columns([1, 1.2, 1.2], gap="medium")
        with filter_col1:
            use_date_filter = st.checkbox("Filter by date", value=False)
        with filter_col2:
            selected_date = st.date_input(
                "Appointment Date",
                value=date.today(),
                format="YYYY-MM-DD",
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
    normalized_query = search_query.strip().casefold()
    if normalized_query:
        appointments = [
            appt
            for appt in appointments
            if normalized_query in appt["patient_name"].casefold()
            or normalized_query in appt["doctor_name"].casefold()
        ]

    st.markdown(
        '<div class="mb-panel-header" style="margin-top:0.85rem; margin-bottom:0.65rem;">'
        '<span class="mb-panel-title">Appointment Directory</span>'
        f'<span class="mb-panel-meta">Showing {len(appointments)} appointment(s)</span>'
        "</div>",
        unsafe_allow_html=True,
    )

    if appointments:
        render_appointments_table(
            appointments,
            columns=[
                "ID",
                "Patient Name",
                "Doctor",
                "Date",
                "Time",
                "Status",
                "Reason",
            ],
        )
    else:
        st.info("No appointments match your search and selected filters.")


def render_edit_appointment() -> None:
    """Render the interface to update an existing appointment."""
    st.markdown(
        '<div class="mb-section-head">'
        '<div class="mb-section-title">Edit Appointment</div>'
        '<div class="mb-section-desc">Select an existing appointment to update its doctor, date, time, status, or notes.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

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

    with st.container(border=True):
        selected_id = st.selectbox(
            "Select an appointment to update",
            options=list(option_labels.keys()),
            format_func=lambda appt_id: option_labels[appt_id],
            key="edit_appointment_id",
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
        col1, col2 = st.columns(2, gap="large")
        with col1:
            st.markdown(
                '<div class="mb-form-group-title">Patient Details</div>',
                unsafe_allow_html=True,
            )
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
            st.markdown(
                '<div class="mb-form-group-title">Schedule & Status</div>',
                unsafe_allow_html=True,
            )
            appointment_date = st.date_input(
                "Appointment Date *",
                value=current_date,
                format="YYYY-MM-DD",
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
    st.markdown(
        '<div class="mb-section-head">'
        '<div class="mb-section-title">Cancel Appointment</div>'
        '<div class="mb-section-desc">Mark an appointment as Cancelled. Records are preserved in the database for clinic audit history.</div>'
        "</div>",
        unsafe_allow_html=True,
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

        with st.container(border=True):
            selected_id = st.selectbox(
                "Select an appointment to cancel",
                options=list(option_labels.keys()),
                format_func=lambda appt_id: option_labels[appt_id],
                key="cancel_appointment_id",
            )

        appt = get_appointment_by_id(selected_id)
        if appt:
            safe_patient = html.escape(appt["patient_name"])
            safe_doctor = html.escape(appt["doctor_name"])
            safe_date = html.escape(appt["appointment_date"])
            safe_time = html.escape(appt["appointment_time"])
            safe_reason = html.escape(appt["reason"] or "—")
            status_pill = status_badge_html(appt["status"])

            st.markdown(
                '<div class="mb-detail-card">'
                '<div class="mb-detail-grid">'
                f'<div><div class="mb-detail-label">Patient</div><div class="mb-detail-val">{safe_patient}</div></div>'
                f'<div><div class="mb-detail-label">Doctor</div><div class="mb-detail-val">{safe_doctor}</div></div>'
                f'<div><div class="mb-detail-label">Date &amp; Time</div><div class="mb-detail-val mb-mono">{safe_date} at {safe_time}</div></div>'
                f'<div><div class="mb-detail-label">Current Status</div><div class="mb-detail-val">{status_pill}</div></div>'
                f'<div style="grid-column: 1 / -1;"><div class="mb-detail-label">Reason</div><div class="mb-detail-val">{safe_reason}</div></div>'
                "</div>"
                "</div>",
                unsafe_allow_html=True,
            )

            pending_cancel_id = st.session_state.get("pending_cancel_id")
            if pending_cancel_id is not None and pending_cancel_id != selected_id:
                st.session_state.pop("pending_cancel_id")
                pending_cancel_id = None

            if pending_cancel_id == selected_id:
                st.warning(
                    f"Are you sure you want to cancel appointment #{selected_id} "
                    f"for {appt['patient_name']} with {appt['doctor_name']}?"
                )
                confirm_col, keep_col = st.columns(2)
                with confirm_col:
                    confirm_cancel = st.button(
                        "Confirm Cancellation",
                        type="primary",
                        key=f"confirm_cancel_{selected_id}",
                    )
                with keep_col:
                    keep_appointment = st.button(
                        "Keep Appointment",
                        key=f"keep_appointment_{selected_id}",
                    )

                if keep_appointment:
                    st.session_state.pop("pending_cancel_id", None)
                    st.rerun()
                if confirm_cancel:
                    try:
                        if cancel_appointment(selected_id):
                            st.session_state.pop("pending_cancel_id", None)
                            st.session_state["cancel_success_msg"] = (
                                f"Appointment #{selected_id} has been marked as Cancelled."
                            )
                            st.rerun()
                        else:
                            st.error("Appointment could not be found.")
                    except ValidationError as exc:
                        st.error(str(exc))
            elif st.button(
                "Cancel Appointment",
                type="primary",
                key=f"request_cancel_{selected_id}",
            ):
                st.session_state["pending_cancel_id"] = selected_id
                st.rerun()
    else:
        st.info("There are no active appointments to cancel.")

    cancelled_appointments = get_appointments(filter_status="Cancelled")
    st.markdown(
        '<div class="mb-panel-header" style="margin-top:1.4rem; margin-bottom:0.65rem;">'
        '<span class="mb-panel-title">Cancelled Appointments History</span>'
        f'<span class="mb-panel-meta">{len(cancelled_appointments)} record(s)</span>'
        "</div>",
        unsafe_allow_html=True,
    )
    if cancelled_appointments:
        render_appointments_table(
            cancelled_appointments,
            columns=["ID", "Patient Name", "Doctor", "Date", "Time", "Status"],
        )
    else:
        st.caption("No cancelled appointments recorded yet.")


def apply_appointment_row_action() -> None:
    """Route a table action to the existing edit or cancellation workflow."""
    if "mb_action" not in st.query_params:
        return

    action = st.query_params.get("mb_action")
    appointment_id = st.query_params.get("appointment_id")
    del st.query_params["mb_action"]
    if "appointment_id" in st.query_params:
        del st.query_params["appointment_id"]

    if action not in {"edit", "cancel"}:
        st.session_state["row_action_error"] = "The requested appointment action is invalid."
        return

    try:
        parsed_id = int(appointment_id)
    except (TypeError, ValueError):
        st.session_state["row_action_error"] = "The selected appointment ID is invalid."
        return

    appointment = get_appointment_by_id(parsed_id)
    if appointment is None:
        st.session_state["row_action_error"] = "The selected appointment could not be found."
        return
    if action == "cancel" and appointment["status"] == "Cancelled":
        st.session_state["row_action_error"] = "This appointment has already been cancelled."
        return

    st.session_state["current_page"] = (
        "Edit Appointment" if action == "edit" else "Cancel Appointment"
    )
    selection_key = (
        "edit_appointment_id" if action == "edit" else "cancel_appointment_id"
    )
    st.session_state[selection_key] = parsed_id


def main() -> None:
    """Run the MediBook Streamlit application."""
    apply_custom_styles()
    apply_appointment_row_action()
    page = render_sidebar()
    render_header(page)
    if "row_action_error" in st.session_state:
        st.error(st.session_state.pop("row_action_error"))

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
