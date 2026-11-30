# CS Department Workshop & Seminar Portal (`workshop_portal`)

Django web portal for managing postgraduate computer science workshops, seminar series, participant registrations with profile photos, and validated workshop proposals.

## Features
- **Accounts & Profile Photo Management**: Registration, Login, Logout, and profile editing with JPG/PNG/WEBP image validation (max 2 MB, verified with Pillow).
- **Workshop CRUD (Django ORM)**: Authenticated coordinators/users can create, view, edit, and delete workshop records with ownership enforcement and seat reservation tracking.
- **Validated Workshop Proposals**: Prospective participants and speakers can submit proposals with client-side and server-side validation on dates, emails, duration, and expected seats.
- **Pagination & Filtering**: 5 workshops per page with Previous/Next/page-number links, keyword search, format filter, and graceful handling of non-integer or out-of-range `?page=` values.

## Local Setup
```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_workshops
python manage.py runserver
```

Sample seeded accounts:
- **Admin / Superuser (`/manage/login/` and `/admin/`)**: `admin` / `AdminPass123!`
- **Staff Coordinator (`/manage/login/` and `/admin/`)**: `coordinator` / `PortalPass123!`
- **Regular Participant (`/accounts/login/`)**: `ananya` / `PortalPass123!`

## Running Tests
```bash
python manage.py test
```

## Production / Hosting (Render, Railway, or PythonAnywhere)
Set environment variables from `.env.example`:
- `DJANGO_DEBUG=False`
- `DJANGO_SECRET_KEY=<strong-random-key>`
- `DJANGO_ALLOWED_HOSTS=your-domain.onrender.com`
- `CSRF_TRUSTED_ORIGINS=https://your-domain.onrender.com`
- `DJANGO_SERVE_MEDIA=True` (for single-container PaaS with persistent disk)

Run:
```bash
python manage.py collectstatic --noinput
python manage.py migrate
gunicorn workshop_portal.wsgi:application
```
