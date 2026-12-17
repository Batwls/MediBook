# MediBook — Clinic Appointment Management System

**Course:** Management and IT-Consulting in Health Service (WS 2026/27)  
**Purpose:** Academic demonstration project illustrating Agile software development, automated testing, and a working CI/CD pipeline for a healthcare web application.  
**Live Application:** [https://medibook-j2g4.onrender.com/](https://medibook-j2g4.onrender.com/)  
**GitHub Repository:** [https://github.com/Batwls/MediBook](https://github.com/Batwls/MediBook)

> **Disclaimer:** MediBook is built exclusively for academic demonstration. All sample records are fictional. Do not enter, collect, or store real patient medical data.

---

## 1. Project Description

**MediBook** is a lightweight web-based Clinic Appointment Management System designed for small medical clinics. It helps clinic receptionists replace paper appointment books with a clean digital interface to schedule, view, filter, update, and cancel patient appointments while preventing scheduling conflicts.

---

## 2. Project Objectives

- Digitize core reception workflows (scheduling, viewing, editing, and cancelling appointments) in a beginner-friendly architecture.
- Enforce healthcare scheduling rules such as non-empty patient/doctor names, no past-date bookings, and prevention of doctor double-booking.
- Separate user interface logic (`app.py`), validation rules (`validation.py`), and database persistence (`database.py`) for maintainability and testability.
- Demonstrate a real Continuous Integration and Continuous Deployment (CI/CD) workflow using **GitHub Actions**, **Pytest**, and **Render**.

---

## 3. Features

- **Dashboard:** Shows total appointments, today's active appointments, upcoming scheduled appointments, an overview by status (`Scheduled`, `Completed`, `Cancelled`), and today's schedule.
- **Add New Appointment:** Form with Patient Name, optional Patient Email, Doctor Name, Date, Time, optional Reason, and Status (defaults to `Scheduled`).
- **View Appointments:** Clean tabular view with filtering by appointment date and status.
- **Edit Appointment:** Update doctor, date, time, status, or patient details on an existing record.
- **Cancel Appointment:** Marks an appointment's status as `Cancelled` while preserving the record in SQLite for auditability.
- **Input Validation & Conflict Prevention:**
  - Rejects empty patient or doctor names.
  - Rejects appointment dates in the past.
  - Validates optional email formatting and time formatting.
  - Prevents double-booking the same doctor at the same date and time (cancelled slots become available again).

---

## 4. Technology Stack

| Layer | Technology |
| --- | --- |
| Programming Language | Python 3.11+ |
| Web User Interface | Streamlit |
| Database | SQLite (standard library `sqlite3`) |
| Automated Testing | Pytest |
| Version Control | Git & GitHub |
| CI/CD Automation | GitHub Actions |
| Cloud Hosting | Render |

---

## 5. Project Structure

```text
MediBook/
├── .github/
│   └── workflows/
│       └── main.yml        # GitHub Actions CI/CD workflow
├── .streamlit/
│   └── config.toml         # Calm blue/white/grey Streamlit theme
├── tests/
│   ├── conftest.py         # Isolated temporary SQLite test fixture
│   ├── test_database.py    # Database CRUD, filtering, and double-booking tests
│   └── test_validation.py  # Input validation unit tests
├── app.py                  # Streamlit user interface
├── database.py             # SQLite initialization, demo seeding, and queries
├── validation.py           # Pure input validation functions
├── render.yaml             # Render Web Service configuration
├── requirements.txt        # Python dependencies
├── .gitignore              # Ignored local/cache/database files
└── README.md               # Project documentation
```

---

## 6. Installation Instructions

### Prerequisites

- Python **3.11** or higher installed locally
- Git installed locally

### Local Setup

1. Clone or open the project directory:

   ```bash
   cd MediBook.26
   ```

2. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # On macOS / Linux
   # .venv\Scripts\activate    # On Windows
   ```

3. Install dependencies:

   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

---

## 7. Running the Application Locally

Start the Streamlit development server:

```bash
streamlit run app.py
```

When the application starts:
1. It automatically initializes `medibook.db` if it does not already exist.
2. It inserts fictional sample appointments once (only when the `appointments` table is empty).
3. Open the local URL shown in the terminal (typically `http://localhost:8501`) in your web browser.

---

## 8. Running Automated Tests

Tests use Pytest with an isolated temporary SQLite database (`tmp_path`) so the demonstration database (`medibook.db`) is never modified.

Run the full test suite:

```bash
pytest -v
```

### What Is Tested

- **`tests/test_validation.py`**:
  - Valid input normalization
  - Empty patient name rejection
  - Empty doctor name rejection
  - Past appointment date rejection
  - Optional email validation and invalid email rejection
  - Invalid time format and invalid status rejection
- **`tests/test_database.py`**:
  - Adding and retrieving appointments
  - Filtering appointments by date and status
  - Updating appointment doctor, date, time, and status
  - Cancelling appointments without deleting records
  - Rejecting invalid data in the persistence layer
  - Preventing double-booking for the same doctor, date, and time
  - Preventing duplicate sample data on repeated startup
  - Computing accurate dashboard summary counts

---

## 9. GitHub Setup Instructions

1. Create a new repository on GitHub (for example, `medibook`).
2. Initialize Git locally and push your code to the `main` branch:

   ```bash
   git init
   git branch -M main
   git add .
   git commit -m "Initial MediBook application with tests and CI/CD pipeline"
   git remote add origin https://github.com/<your-username>/medibook.git
   git push -u origin main
   ```

---

## 10. Render Deployment Instructions

Live deployment URL: **[https://medibook-j2g4.onrender.com/](https://medibook-j2g4.onrender.com/)**

1. Log in to [Render](https://render.com/) and click **New +** -> **Web Service**.
2. Connect your GitHub account and select your `Batwls/MediBook` repository.
3. Render can read settings from `render.yaml`, or you can verify them manually:
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true`
   - **Auto-Deploy:** **No** (`autoDeploy: false` in `render.yaml`, so Render deploys only after GitHub Actions CI passes)
4. Create the web service and wait for the initial build/setup.
5. In your Render service dashboard, open **Settings** -> **Deploy Hook**, and copy the **Deploy Hook URL**.
6. In your GitHub repository, go to **Settings** -> **Secrets and variables** -> **Actions** -> **New repository secret**:
   - **Name:** `RENDER_DEPLOY_HOOK`
   - **Value:** Paste the Render Deploy Hook URL
7. Click **Add secret**.

> **Important Note on SQLite Persistence on Render:** Render's free tier uses an ephemeral filesystem, which means `medibook.db` resets whenever the service restarts or redeploys. Because `init_db()` runs on startup, MediBook automatically recreates the table and fictional sample data after every deploy, which is ideal for an academic demo.

---

## 11. CI/CD Pipeline Explanation

The pipeline is defined in [`.github/workflows/main.yml`](.github/workflows/main.yml) and separates **Continuous Integration (CI)** and **Continuous Deployment (CD)** into two dependent jobs.

### CI/CD Architecture Diagram

```mermaid
flowchart LR
    A["Developer pushes or opens PR on main"] --> B["GitHub Actions: Stage 1 CI"]
    B --> C["Checkout code and setup Python 3.11"]
    C --> D["Install dependencies from requirements.txt"]
    D --> E["Run Pytest suite"]
    E -->|Tests Fail| F["Workflow fails and deployment is blocked"]
    E -->|Tests Pass on PR| G["PR marked ready for review"]
    E -->|Tests Pass on push to main| H["GitHub Actions: Stage 2 CD"]
    H --> I["Trigger Render Deploy Hook secret"]
    I --> J["Render builds and deploys MediBook"]
```

### Stage 1 — Continuous Integration (`test` job)

Triggered on every `push` to `main` and every `pull_request` targeting `main`:
1. Checks out the repository code (`actions/checkout@v4`).
2. Installs Python 3.11 (`actions/setup-python@v5`).
3. Installs dependencies from `requirements.txt`.
4. Executes `pytest -v` against an isolated temporary test database.
5. Reports pass/fail status in GitHub Actions.

### Stage 2 — Continuous Deployment (`deploy` job)

Triggered **only** when:
- The `test` job succeeds (`needs: test`), **and**
- The event is a `push` to `main` (`github.event_name == 'push' && github.ref == 'refs/heads/main'`).

Actions:
1. Reads the `RENDER_DEPLOY_HOOK` URL from GitHub Actions encrypted secrets (never hardcoded).
2. Sends an HTTP `POST` request to Render's Deploy Hook to trigger a live deployment.
3. If CI tests fail, this stage is skipped automatically so broken code is never deployed.
