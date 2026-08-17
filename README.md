# EventFlow — Smart Event Management System

EventFlow is a modern, full-stack Smart Event Management System designed to handle the complete lifecycle of an event:
**CREATE → DISCOVER → REGISTER → VERIFY → ATTEND → ANALYZE**

Built with a clean Python Flask backend, SQLite database, and a responsive modern SaaS design interface.

---

## 🚀 Features

- **Event Discovery & Filtering**: Search and filter upcoming events by title, description, or category (Technology, Workshop, Conference, Cultural, Sports, Other).
- **Role-Based Access Control**: Separate capabilities for **Participants** and **Organizers**.
- **Participant Portal**:
  - Browse events and view real-time available seats.
  - Register for events with instant validation (duplicate prevention, capacity limits, registration deadline checks).
  - Access personal **Digital Passes** with auto-generated dynamic QR Codes.
  - Submit event ratings (1-5 stars) and feedback comments.
- **Organizer Dashboard**:
  - Live metric cards (Total Events, Total Registrations, Unique Participants, Checked-In Attendance).
  - Create and edit event details (Save as Draft or Publish).
  - Manage attendance roster with manual check-in or fast QR token verification.
  - Review aggregated community feedback and rating analytics.

---

## 🛠️ Technology Stack

- **Backend**: Python 3.8+, Flask, Werkzeug (Password Hashing & Session Management)
- **Database**: SQLite3 (Auto-initialized with seed data)
- **QR Engine**: `qrcode`, `Pillow`
- **Frontend**: HTML5, Vanilla CSS3 (Custom Design Tokens), JavaScript (ES6)

---

## 📁 Project Structure

```text
event_management_system/
├── app.py                      # Main Flask application & routes
├── requirements.txt            # Python dependencies
├── README.md                   # Setup and usage guide
├── .gitignore                  # Git ignore rules for cached/temp files
├── test_app.py                 # Automated end-to-end test suite
│
├── database/
│   └── event_management.db     # SQLite database (Auto-created on first run)
│
├── utils/
│   ├── __init__.py
│   └── database.py             # Database schema, helper functions & initial seeding
│
├── templates/                  # Jinja2 HTML templates
│   ├── base.html               # Main layout wrapper
│   ├── index.html              # Landing & event discovery page
│   ├── login.html              # User authentication login
│   ├── register.html           # User account creation
│   ├── event.html              # Event detail view & registration action
│   ├── my_events.html          # Registered events list
│   ├── ticket.html             # Digital ticket pass with QR Code
│   ├── dashboard.html          # Organizer overview dashboard
│   ├── create_event.html       # Event creation form
│   ├── manage_event.html       # Event editing form
│   ├── attendance.html         # Attendance check-in roster
│   └── feedback.html           # Rating and review submission
│
└── static/                     # Static frontend assets
    ├── css/
    │   └── style.css           # Custom SaaS stylesheet
    └── js/
        └── script.js           # Client-side dynamic search & filtering
```

---

## 💻 Quick Start & Running Locally

### 1. Clone the Repository
```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd event_management_system
```

### 2. Install Required Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
python app.py
```

Open your browser and navigate to:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🔐 Default Demo Credentials

The database auto-initializes with seed data and demo accounts on first launch:

### 👑 Organizer Account
* **Email**: `admin@eventflow.com`
* **Password**: `admin123`

### 👤 Participant Account
* **Email**: `test@example.com`
* **Password**: `Test123!`

---

## 🧪 Running Automated Tests

To execute the 12-step end-to-end verification suite:

```bash
python test_app.py
```

---

## 📦 GitHub Submission Guide

When committing and uploading this project to GitHub, include only source files:

### Files/Folders to Upload:
- `app.py`
- `requirements.txt`
- `README.md`
- `.gitignore`
- `test_app.py`
- `database/`
- `templates/`
- `static/`
- `utils/`

### Files Automatically Ignored (Do NOT commit):
- `__pycache__/` and `*.pyc`
- `venv/` or `env/` (Virtual environments)
