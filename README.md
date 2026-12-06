# ReTrack — Lost and Found

ReTrack is a Django lost-and-found system for a school or organization. It uses PostgreSQL and server-rendered Django templates. The two application roles are **Admin** and **Member**.

## Links

- **Deployment:** Pending Render service creation. Replace this line with the public HTTPS URL after deployment.
- **GitHub repository:** https://github.com/CharlesBullo/ReTrack-Bullo-CharlesDarwin-G2

## Implemented features

- Account registration, login/logout, role-specific dashboards, and profile editing.
- Group creation and joining by join code, membership management, and group-scoped reports.
- Create and browse lost/found reports with category, location, date, optional photo, filters, and pagination.
- Members can mark their own report as found; other users cannot remove it.
- Access controls protect role pages and private group reports; logout requires POST/CSRF protection.
- Admin and member dashboard counts, plus a custom production 404 page.

Automatic item matching, in-app messaging/notifications, and report history are not implemented. The Supabase Storage backend is implemented but not yet provisioned; production refuses to start without its bucket and credentials so uploaded photos are not silently placed on Render's temporary filesystem. Local development uses `MEDIA_ROOT`.

## Local setup (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with a development secret and PostgreSQL/Supabase credentials.
python manage.py migrate
python manage.py runserver 8080
```

Open http://127.0.0.1:8080/. Set `DJANGO_DEBUG=True` only for local development. New registrations are Members; promote roles through Django admin or the database as appropriate.

## Render deployment (production)

The repository includes `render.yaml`. Deploy the `main` branch as a Blueprint/web service on Render, then connect a hosted PostgreSQL database (the project is configured for PostgreSQL, not SQLite). In the Render service environment, set:

- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` from the hosted PostgreSQL provider; set `DB_SSLMODE=require` when required by that provider.
- Supabase Storage values `SUPABASE_PROJECT_REF`, `SUPABASE_STORAGE_BUCKET`, `SUPABASE_S3_ACCESS_KEY`, and `SUPABASE_S3_SECRET_KEY`. Create a private bucket and enable its S3 protocol credentials; uploaded media uses signed URLs so photos persist outside Render's temporary filesystem.
- `DJANGO_SECRET_KEY` (Render generates one from the Blueprint), and keep `DJANGO_DEBUG=false`.
- `DEMO_ADMIN_PASSWORD` and `DEMO_MEMBER_PASSWORD` to test-only passwords of at least 12 characters. These create the demo accounts below; do not reuse personal or production credentials.

The Blueprint installs Gunicorn and WhiteNoise, runs `collectstatic`, applies migrations on service startup, enables HTTPS-aware secure settings, and seeds sample group/report data when both demo passwords are configured. Render supplies the service hostname; Django adds it to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` automatically.

After the service is live, replace the pending Deployment link above with its `https://…onrender.com` address. Render's free web service may sleep when idle and can take longer on the first request after sleeping.

## Git workflow

Deployment changes are on `deploy/production-settings`, based on `develop`. Submit a pull request from that branch into `develop`, then submit a pull request from `develop` into `main`. Render is configured to deploy from `main`.

## Demonstration accounts

The following accounts are created by `python manage.py seed_demo_data` when the two password environment variables are set. **The passwords are intentionally test-only.**

| Role | Username | Password |
|---|---|---|
| Admin | `demo-admin` | Set `DEMO_ADMIN_PASSWORD` in Render; publish the chosen test password here after deployment. |
| Member | `demo-member` | Set `DEMO_MEMBER_PASSWORD` in Render; publish the chosen test password here after deployment. |

The seeder creates a demo school group, memberships, and one lost plus one found report. It is safe to rerun and refreshes the demo account passwords from the environment.

## Project map

| Requirement | Location |
|---|---|
| Registration, login, profile | `accounts/forms.py`, `accounts/views.py` |
| Role access controls | `accounts/decorators.py` |
| Lost/found reports | `items/models.py`, `items/views.py` |
| Groups and memberships | `organizations/models.py`, `organizations/views.py` |
| Demo accounts and data | `accounts/management/commands/seed_demo_data.py` |
| Production configuration | `render.yaml`, `retrack/settings.py` |

## SRS

A draft SRS PDF and editable Markdown source are in `docs/`. Replace the pending deployment link and test-password placeholders after Render is provisioned to finalize the submission. The existing PD2/PD3 submissions are retained there for reference.
