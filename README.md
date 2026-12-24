# Savingwise

Track income and expenses in rupees. Compare cash flow over 3, 6 or 12 months, explore spending by category and export your history as a spreadsheet-friendly CSV.

This branch uses Python 3.12, FastAPI, NiceGUI, Jinja and Supabase. The original rocket illustration, responsive styles and motion are bundled locally. Browser helpers handle pointer motion, menu controls, password visibility and old links. Python handles accounts, transactions, filtering, charts and exports.

## Run locally

From the project folder in a regular Windows terminal, run

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

On macOS or Linux, run

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Open [Savingwise](http://127.0.0.1:8080) and choose **Try live demo**. Demo data is submitted only to calculate the view and is never saved to Supabase. Open a fresh demo to reset it. Use sample entries only. Dates use India Standard Time.

## Connect accounts

Copy `.env.example` to `.env` and set `SUPABASE_PUBLISHABLE_KEY` to the project's publishable key. Restart the app. The existing `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` variables also work. Keep credentials out of Git and use only the publishable or legacy anon key.

The existing Savingwise database already has the `transactions` table. To enable monthly budgets, the `public.monthly_category_totals` aggregation view (keeping the 3M/6M/12M charts fast as transactions grow), and the composite `(user_id, date desc, id asc)` index on an existing project, run `supabase/migrations/20261224_monthly_budgets_and_analytics.sql` in the Supabase SQL Editor. Until that migration is applied, the dashboard automatically falls back to computing charts from raw transactions and hides budget editing. For a **new** Supabase project only, use `supabase/schema.sql`, enable email/password authentication, and set the Auth Site URL for the confirmation email. After confirmation, return to the Python site and log in.

Supabase verifies the access token for each account request. Row-level security controls ownership. The server stores the session in HttpOnly cookies marked Secure on HTTPS, rotates tokens when needed and disables caching of private responses. Sessions expire after 24 hours without renewal.

## Run tests

With the virtual environment active, run `python -m unittest discover -s tests`. Tests use fake account responses and make no network calls.

## Hosting

The public app runs on Vercel as a stateless FastAPI service. The Dockerfile starts the same service on port 8080. Set PUBLIC_ORIGIN to the exact HTTPS origin when using a reverse proxy.

```sh
docker build -t savingwise .
docker run --rm --env-file .env -p 127.0.0.1:8080:8080 savingwise
```

The migration branch disables automatic Git previews. Deploy the tested Git commit with the FastAPI preset and keep the existing project variables. The local NiceGUI version remains available via `python -m pip install -r requirements-local.txt` and `python desktop.py`. It uses one process and in-memory sessions.

Inter is bundled under the SIL Open Font License in `public/static/Inter-LICENSE.txt`.
