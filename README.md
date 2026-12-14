# AI-Based Smart Library Management System

A Django web application for library members, librarians, and administrators. It supports catalogue search, book inventory, lending and returns, reservations, overdue fines, reading-history-based recommendations, and staff reports.

## Requirements

- Python 3.12+
- MySQL 8.0+

## Setup on Windows

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Create the database and application account in MySQL (substitute a strong password):

```sql
CREATE DATABASE smart_library CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'smart_library'@'localhost' IDENTIFIED BY 'change-this-password';
GRANT ALL PRIVILEGES ON smart_library.* TO 'smart_library'@'localhost';
```

Set `DB_USER` and `DB_PASSWORD` in `.env` to match that account. Then initialize and run:

```powershell
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. Sign in with the superuser account to administer the site. Grant the **Librarian** group to staff accounts in Django admin; newly registered accounts use the **Member** role.

`seed_demo` is optional and adds a small fictional sample catalogue. To preview the interface without MySQL, explicitly set `DB_ENGINE=sqlite` in `.env`; MySQL is the default and database connection errors are not hidden.

Library records entered through the web application are stored in the configured database. Staff can add users, categories, and books from the staff dashboard; members can also register through the site. Staff-created users receive member accounts; use Django admin to grant staff privileges. The root-level `library.db.py` script is a separate SQLite demo and does not populate the Django/MySQL database.

## Features

- Django authentication with member, librarian, and administrator access.
- Book and category catalogue, availability, and title/author/category/ISBN search.
- Member registration and staff member administration.
- Lending and return workflows with stock updates and configurable per-day late fines.
- Reservations for unavailable titles, promoted when stock becomes available.
- Recommendations ranked from the member's borrowing history and preferred categories.
- Staff dashboard with circulation, overdue, and popular-book summaries.

Recommendations use a lightweight, explainable similarity score based on reading history and categories; the system does not require an external AI service.
