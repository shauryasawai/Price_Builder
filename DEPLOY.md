# Deploying Frido Pricing Builder to Vercel

- **Auth**: environment credentials + signed-cookie sessions (no user table).
- **Static**: served by WhiteNoise (no `collectstatic`).
- **Data**: reads `data/products.json`; if `DATABASE_URL` is set it uses Postgres
  so the **COGS upload persists** (otherwise reads are fine but uploads can't save).

All pages require login, so data is never exposed without valid credentials.

## 1. (For working COGS upload) Create a free Postgres DB
Recommended: **Neon** (https://neon.tech) — free, serverless, no card.
1. Sign up -> New Project.
2. Copy the **pooled** connection string (Neon shows a "Pooled connection" toggle):
   `postgresql://USER:PASSWORD@ep-xxxx-pooler.REGION.aws.neon.tech/DBNAME?sslmode=require`
   (Supabase works too: Project -> Settings -> Database -> Connection string / Pooler.)

## 2. Initialise the database (run once, from your machine)
```
# point your local shell at the cloud DB, then migrate + seed
set DATABASE_URL=postgresql://...pooler...sslmode=require   # Windows (use export on mac/linux)
pip install -r requirements.txt
python manage.py migrate
python manage.py load_cogs        # loads the bundled products.json into Postgres
```

## 3. Push to Git and import in Vercel
Commit the `Price_Builder/` folder, "Add New Project" in Vercel (auto-detects vercel.json).

## 4. Vercel -> Settings -> Environment Variables
| Variable | Value |
|----------|-------|
| `DJANGO_SECRET_KEY` | long random string |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_PRODUCTION` | `1` |
| `APP_USERNAME` | login username |
| `APP_PASSWORD` | strong password |
| `DATABASE_URL` | the Neon/Supabase pooled URL (enables uploads) |
| `DJANGO_ALLOWED_HOSTS` | `.vercel.app,yourdomain.com` (optional) |

Generate a secret: `python -c "import secrets; print(secrets.token_urlsafe(50))"`

## 5. Deploy
Visit the URL -> `/login/` -> sign in. The COGS drag-and-drop now persists to Postgres.

## Running locally
```
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate          # local SQLite (no DATABASE_URL)
python manage.py load_cogs
python manage.py runserver
```
`.env` is loaded automatically. Default login: admin / frido@2026 (change it).
Leave `DATABASE_URL` unset locally to use SQLite, or set it to use the same cloud DB.
