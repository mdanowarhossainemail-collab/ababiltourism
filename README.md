# ababiltourism

A Django-based travel agency management system (Hajj/Umrah ticketing) with:

- Custom user accounts with **Admin / User** roles
- Ticket booking with auto-generated IDs (`ABABIL-YYYYMMDD-NNNN`), search, filters, manage view
- PDF ticket generation (single + bulk print) via xhtml2pdf
- Dashboard + Admin Dashboard with revenue/status charts (Chart.js)
- Statistics & reports (top routes, top packages, status distribution)
- Service pricing management (transportation, accommodation, packages)
- Notices & announcements (login/dashboard banners, read tracking)
- Activity logs (who did what, when, from which IP)
- Work hour tracking + configurable payment rules + reports
- Return journey export (CSV + PDF)
- Print queue for paid/urgent tickets
- Database backup / table-size overview page
- Django admin enabled for all models at `/django-admin/`

## 1. Requirements

- Python 3.10+ (you're on WSL Ubuntu, so this should already be available)
- pip / venv

Check with:

```bash
python3 --version
```

## 2. Setup on WSL Ubuntu

Unzip the project, then from inside the `ababiltourism` folder:

```bash
# create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# install dependencies
pip install -r requirements.txt

# apply database migrations (uses SQLite by default — zero config)
python manage.py migrate

# create your admin login
python manage.py createsuperuser
```

When `createsuperuser` asks for details, remember the username/password — you'll use it to sign in.
After creating it, make sure the account has admin rights inside the app (not just Django's `is_superuser`):

```bash
python manage.py shell -c "
from accounts.models import User
u = User.objects.get(username='YOUR_USERNAME')
u.role = 'admin'
u.save()
"
```

(Optional) Load sample service pricing + demo tickets so the dashboard isn't empty:

```bash
python manage.py seed_demo
```

## 3. Run the development server

```bash
python manage.py runserver 0.0.0.0:8000
```

Then open **http://localhost:8000** from your Windows browser (WSL forwards `localhost` automatically on modern WSL2).

- Sign-in page: `/accounts/login/`
- Django admin (bulk edit anything): `/django-admin/`

## 4. Project layout

```
ababiltourism/        # project settings, urls, wsgi/asgi
accounts/             # custom User model, login/logout, user management
tickets/              # Ticket model, ticket CRUD, PDF rendering, return journey export
core/                 # dashboard, service pricing, notices, activity logs, work hours, settings
templates/            # all HTML templates (base.html has the shared navbar/sidebar)
static/css/style.css  # green/gold theme matching the agency branding
```

## 5. Common next steps

- **Switch to PostgreSQL/MySQL for production**: change the `DATABASES` block in `ababiltourism/settings.py`
  and add the relevant driver (`psycopg[binary]` or `mysqlclient`) to `requirements.txt`.
- **Environment variables**: copy `.env.example` to `.env` and load it with `django-environ` or `python-decouple`
  if you want secrets out of `settings.py` (currently it reads plain `os.environ`, which already works if you
  `export` the same variable names before running `manage.py`).
- **Styling**: everything lives in `static/css/style.css` plus inline Bootstrap classes in the templates — easy
  to reskin.
- **Roles**: `accounts.User.role` is `"admin"` or `"user"`. Admin-only views are protected by the
  `@admin_required` decorator in `accounts/decorators.py`.
- **PDF styling**: ticket PDFs are plain HTML/CSS rendered by `xhtml2pdf` in `tickets/pdf_utils.py` —
  edit `templates/tickets/pdf/ticket_pdf.html` to change the printed ticket layout.
- **Work hour payment rules**: editable at `/work-hour-settings/` (admin only) without touching code.

## 6. Known limitations to build out further

- Bulk ticket import/export to Excel isn't wired up yet (CSV export exists for Return Journey only).
- "Database Backup" page shows table sizes and explains how to run `dumpdata`; it doesn't yet produce a
  downloadable file from the browser — wire that up with a background task if you need one-click backups.
- No email/SMS notifications yet (e.g. payment reminders) — the `Notice` model could be extended for this.
- No test suite included — recommend adding `pytest-django` tests for `Ticket.save()` (ID generation) and
  the PDF views before deploying to production.
