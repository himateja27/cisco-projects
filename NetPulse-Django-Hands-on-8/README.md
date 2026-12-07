# NetPulse Django Hands-on 8

A beginner-friendly Django device-monitoring application using Django ORM, SQLite, Django Admin, server-rendered templates, and plain CSS. This project has its own database and does not connect to any other NetPulse project.

## Requirements

- Python 3.12 or later
- PowerShell on Windows, or a terminal on macOS/Linux

Check your Python version:

```powershell
python --version
```

Create and activate a virtual environment in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use this for the current terminal only, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install project requirements:

```bash
python -m pip install -r requirements.txt
```

## Project structure

```text
NetPulse-Django-Hands-on-8/
├── manage.py
├── netpulse_django/       # project settings and root URLs
├── devices/               # Device model, Admin, views, templates, CSS, tests
├── requirements.txt
└── db.sqlite3             # created locally after migrations; ignored by Git
```

The Django project package is named `netpulse_django`; its `manage.py` is at the project root. The `devices` app uses Django's default SQLite backend at `db.sqlite3` in this folder only.

## Migrations and checks

Run these commands from the project root with `.venv` activated:

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test devices
```

The project has an initial `devices` migration. Django tests create and tear down an isolated test database; they do not insert or clear records in your local `db.sqlite3`.

## Django Admin

Create your own administrator interactively:

```bash
python manage.py createsuperuser
```

Django prompts for a username, email, and password in the terminal. No superuser or credentials are created by this project setup.

Start the application:

```bash
python manage.py runserver
```

- Dashboard: <http://127.0.0.1:8000/>
- Device inventory: <http://127.0.0.1:8000/devices/>
- Django Admin: <http://127.0.0.1:8000/admin/>

The dashboard's **Add Device** link resolves the `admin:devices_device_add` URL name, so it follows Django's Admin URL configuration rather than a hardcoded path.

## Demo devices

Seed the predefined records with:

```bash
python manage.py seed_devices
```

On a fresh database, the command creates 15 devices: five Routers, five Switches, five Servers; 11 Online and four Offline; in Chennai, Bengaluru, Hyderabad, Coimbatore, and Mumbai. Running it again creates zero records and reports the existing/skipped records. It uses `get_or_create(device_id=..., defaults=...)`, so matching demo records and unrelated learner records are never overwritten or deleted.

Dashboard totals always query the current database. With only the predefined demo records, the dashboard shows 15 devices, 11 Online, four Offline, and five distinct locations. If you add records, the totals include them.

## ORM examples

Open the Django shell with `python manage.py shell` and try:

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Online")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="core")
```

Each queryset describes a SQL query. Django's ORM translates `all()` to a `SELECT`, `count()` to a database count, and `filter()` to SQL `WHERE` conditions. Querysets are lazy until evaluated, and values are passed as query parameters rather than interpolated into SQL strings.

## Request flow

```text
Browser → URL configuration → view → model/ORM → SQLite → template → browser
```

The dashboard and inventory URLs dispatch to views. Views query `Device` through the ORM, then pass the resulting values to Django templates. The inventory form uses GET parameters for search, device type, and status; filtering reads records only and does not modify them. `base.html` supplies the shared page shell; `dashboard.html` and `device_list.html` extend it.

## Screenshot checklist

- Dashboard cards show totals from the current database.
- Inventory table shows ID, name, type, IP, status, location, and created date.
- A combined search, type, and status filter returns matching rows; Clear returns the full list.
- Empty inventory displays its empty state.
- Add Device opens the Django Admin form after login.
- At a narrow viewport, the summary cards and inventory table remain readable and the table can scroll horizontally.