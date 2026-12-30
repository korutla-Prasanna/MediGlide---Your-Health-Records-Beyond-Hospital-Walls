
# MediPassport

### A Universal Medical Records Management System

MediPassport is a Django-based web application designed to make patient medical records accessible across multiple hospitals through a unified patient identity system.

The project aims to improve continuity of healthcare by helping hospitals access a patient's authorized medical history and previous medical reports, reducing unnecessary repetition of medical tests.

## Key Features

- **Hospital Registration:** Hospitals can register and manage their profiles.
- **Staff Management:** Hospital staff can log in and access their respective dashboards.
- **Universal Patient Identity:** Patients have a unique MediPassport ID that connects their records across hospitals.
- **Patient Registration:** Hospitals can register patients and associate them with their existing identity.
- **Patient Access Management:** Patient or authorized guardian consent is required before accessing medical records.
- **OTP Verification:** Access requests are verified through OTP authentication.
- **Medical History:** View patient access history and medical visit history.
- **Medical Reports:** View and download patient medical reports.
- **Access Audit Trail:** Maintain records of access requests and related activities.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web framework |
| SQLite | Database |
| HTML5 | Web page structure |
| CSS3 | Styling |
| JavaScript | Frontend interactions |
| Django Admin | Administration |

## Project Structure

```text
MediPassport_New/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── ...
│
├── records/
│   ├── migrations/
│   ├── templates/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── ...
│
├── manage.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/korutla-Prasanna/MediPassport.git
cd MediPassport
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Django secret key

Set the `DJANGO_SECRET_KEY` environment variable before running the project.

Windows PowerShell:

```powershell
$env:DJANGO_SECRET_KEY = "your-generated-secret-key"
```

### 6. Apply database migrations

```bash
python manage.py migrate
```

### 7. Run the development server

```bash
python manage.py runserver 8001
```

Open:

```text
http://127.0.0.1:8001/
```

## Important Notes

- The local development database is not included in this repository.
- Private uploaded medical documents are excluded.
- Configure your own secret key before running the application.
- This repository contains the project source code.

## Developer

**Prasanna Korutla**

B.Tech – Computer Science and Engineering (AI & ML)

GitHub: [korutla-Prasanna](https://github.com/korutla-Prasanna)
