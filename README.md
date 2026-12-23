# Intelligent Patient Registration Agent

An AI-powered hospital patient registration and digital profile management system built with **React.js**, **FastAPI**, **SQLAlchemy**, **MySQL**, **JWT Authentication**, and **Python NLP + Fuzzy Duplicate Detection**.

---

## Features & Modules

1. **Patient Registration (`Module 1`)**
   - Captures Full Name, Date of Birth, Auto-Calculated Age, Gender, Mobile Number, Email Address, Residential Address, Emergency Contact, Blood Group (optional), and Registration Date.
   - Strict client-side and Pydantic v2 server-side input validation with clear field-level error feedback.

2. **AI Patient Information Assistant (`Module 2`)**
   - Interactive chat assistant that collects patient details conversationally (multi-turn Q&A or single-message natural language extraction).
   - Identifies missing required fields, validates extracted inputs, auto-fills the registration form in real time, and requests explicit staff confirmation before saving.

3. **Fuzzy Duplicate Patient Detection (`Module 3`)**
   - Uses `rapidfuzz` + phonetic/identifier normalization across Full Name, Date of Birth (including day/month transposition detection), Mobile Number, and Email.
   - Ranks potential duplicate profiles with risk scores and field-by-field match explanations.
   - **Never automatically merges or deletes records.** Authorized staff review matches side-by-side and confirm either **Existing Patient** or **New Patient**.

4. **Concurrency-Safe Automatic Patient ID Generation (`Module 4`)**
   - Generates unique sequential IDs formatted as `PAT-YYYY-NNNN` (e.g., `PAT-2026-0001`).
   - Uses `patient_id_sequences` with database row-level locking (`SELECT ... FOR UPDATE`) and deadlock/retry protection so simultaneous registrations never collide.

5. **Digital Patient Profile Directory (`Module 5`)**
   - Search by Patient ID, name, mobile, or email; filter by gender, blood group, and status; view full digital profiles and update fields securely.

6. **Hospital Admin Dashboard (`Module 6`)**
   - Displays Total Registered Patients, Today's Registrations, New Patients (7 Days), Possible Duplicate Records, Pending Reviews, 7-day registration trend charts, demographic breakdowns, and non-PII operational audit logs.

---

## Project Structure

```text
Nasscom1/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI application, CORS, lifespan, error handlers
│   │   ├── config.py                # Environment-based settings
│   │   ├── database.py              # SQLAlchemy engine & session factory
│   │   ├── models.py                # ORM models (users, patients, duplicate_review_logs, registration_logs, patient_id_sequences)
│   │   ├── schemas.py               # Pydantic v2 schemas & validators
│   │   ├── auth.py                  # bcrypt password hashing, JWT tokens, RBAC
│   │   ├── routers/
│   │   │   ├── auth.py              # Login & admin staff management
│   │   │   ├── patients.py          # Patient registration, search, view, update
│   │   │   ├── duplicates.py        # Fuzzy duplicate preview, review decision, logs
│   │   │   ├── ai_assistant.py      # Conversational AI intake endpoints
│   │   │   └── dashboard.py         # Admin KPIs, charts, recent activity
│   │   └── services/
│   │       ├── ai_assistant_service.py
│   │       ├── duplicate_detection_service.py
│   │       ├── patient_id_service.py
│   │       └── audit_service.py
│   ├── tests/
│   │   ├── conftest.py
│   │   └── test_api.py
│   ├── requirements.txt
│   └── .env.example
├── database/
│   ├── schema.sql                   # MySQL healthcare_db DDL
│   ├── seed.sql                     # Fictional sample staff & patients
│   └── setup_db.py                  # Python DB initializer & seeder
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── index.css
│       ├── api/client.js
│       ├── context/AuthContext.jsx
│       ├── components/
│       └── pages/
└── README.md
```

---

## Setup & Installation

### 1. MySQL Database Setup

1. Ensure MySQL Server 8.0+ is running locally.
2. Copy `backend/.env.example` to `backend/.env` and update your MySQL credentials and `JWT_SECRET_KEY`:
   ```bash
   cp backend/.env.example backend/.env
   ```
3. Apply the schema and seed fictional sample data using either SQL scripts or the Python setup script:
   ```bash
   # Option A: Using MySQL CLI
   mysql -u root -p < database/schema.sql
   mysql -u root -p < database/seed.sql

   # Option B: Using Python setup script (reads backend/.env)
   python database/setup_db.py
   ```

> **Local Demo / Testing Without MySQL:** You can also set `DATABASE_URL=sqlite:///./healthcare_demo.db` in `backend/.env` to run the entire backend immediately with SQLite for local evaluation.

### 2. Backend Setup (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Interactive API docs will be available at: `http://localhost:8000/docs`

### 3. Frontend Setup (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Fictional Demo Staff Credentials

| Role | Username | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `Admin@1234` | Full access, staff management, profile updates, deactivation |
| **Staff** | `registrar` | `Staff@1234` | Patient registration, AI assistant, duplicate review, profile updates |
| **Doctor** | `dr.mehta` | `Doctor@1234` | View dashboard, patient profiles, duplicate review logs |

---

## Running Automated Tests

```bash
cd backend
pytest -v
```
