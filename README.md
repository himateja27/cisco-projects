# NetPulse Django Hands-on 8

Project 8 is the independent Django edition of NetPulse, using Django ORM, SQLite, Django Admin, server-rendered templates, and plain CSS. The project and complete guide are in [NetPulse-Django-Hands-on-8](NetPulse-Django-Hands-on-8/README.md).

## Setup (Windows PowerShell)

```powershell
cd NetPulse-Django-Hands-on-8
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is blocked, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again. On macOS/Linux, use `python3 -m venv .venv` and `source .venv/bin/activate`.

## Migrate and seed

```bash
python manage.py check
python manage.py migrate
python manage.py seed_devices
python manage.py test
```

The seed command creates 15 demo devices on a fresh database and safely skips existing IDs on later runs. Local `db.sqlite3` is independent of every other NetPulse project and ignored by Git.

## Run

```bash
python manage.py runserver
```

- Dashboard: <http://127.0.0.1:8000/>
- Inventory: <http://127.0.0.1:8000/devices/>
- Django Admin: <http://127.0.0.1:8000/admin/>

Create your own admin account interactively with `python manage.py createsuperuser`. The dashboard and inventory are server-rendered; search, device type, and status filters are handled by Django views and ORM queries.
