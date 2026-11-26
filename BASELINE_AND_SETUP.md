# SE3002 Project Baseline: django-helpdesk

This repository establishes the baseline for the SE3002 project using `django-helpdesk`.

---

## 1. Upstream & Baseline Information

- **Upstream Repository URL:** [https://github.com/django-helpdesk/django-helpdesk.git](https://github.com/django-helpdesk/django-helpdesk.git)
- **Team Repository URL:** [https://github.com/ermish-codes/django-helpdesk.git](https://github.com/ermish-codes/django-helpdesk.git)
- **License:** BSD-3-Clause (confirmed via `LICENSE`)
- **Baseline Branch:** `main`
- **Baseline Commit Hash:** `aa36108baf4c1f8fa2678176d72ef4b34b86d08a`

---

## 2. Prerequisites

- **Python:** Version `>= 3.11` (Python 3.11, 3.12, 3.13, or 3.14)
- **Git**
- **pip** and `venv` module

---

## 3. Installation & Environment Setup

### 3.1 Create and Activate Virtual Environment

**On Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**On Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3.2 Install Dependencies in Editable Mode

Install `django-helpdesk` and its core dependencies in editable mode:
```bash
pip install -e .
```

To install all testing dependencies (including `pytest`, `pytest-django`, `pytest-cov`, `coverage`, and `pytest-playwright`):
```bash
pip install -e ".[test]"
```

---

## 4. Database Setup & Seeding

### 4.1 Apply Migrations
Run the initial database migrations to create the required SQLite schema:
```bash
python manage.py migrate
```

### 4.2 Seed or Reset the Database
Populate the database with demo users, queues, tickets, and knowledge base articles:
```bash
python manage.py demo_data --reset
```
> **Note:** The `--reset` flag flushes existing database contents, reloads default fixtures (`emailtemplate.json` and `demo.json`), and generates realistic demo data.

---

## 5. Running the Development Server

Start the local Django development server:
```bash
python manage.py runserver
```

Once running, access the application in your browser:
- **Public Helpdesk Portal:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Django Administration:** [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## 6. Default Credentials

The seeded demo environment includes the following administrative credentials:

- **Username:** `admin`
- **Password:** `Pa33w0rd`
- **Role:** Superuser / Staff Administrator
- **Email:** `helpdesk@example.com`
