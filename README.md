# Savingwise

Track income and expenses in rupees. Compare cash flow over 3, 6 or 12 months, explore spending by category and export your history as a spreadsheet-friendly CSV.

This branch uses Python 3.12, NiceGUI, Jinja and Supabase. The original rocket illustration, responsive styles and motion are bundled locally. Browser helpers handle pointer motion, menu controls, password visibility and old links. Python handles accounts, transactions, filtering, charts and exports.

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

Open [Savingwise](http://127.0.0.1:8080) and choose **Try live demo**. Demo data stays in the current server session and resets when you reload or leave. Use sample entries only. Dates use India Standard Time.

## Connect accounts

Copy `.env.example` to `.env` and set `SUPABASE_PUBLISHABLE_KEY` to the project's publishable key. Restart the app. The existing `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` variables also work. Keep credentials out of Git and use only the publishable or legacy anon key.

The existing Savingwise database already has the required table. For a **new** Supabase project only, use `supabase/schema.sql`, enable email/password authentication, grant the authenticated role SELECT, INSERT and DELETE on public.transactions, and set the Auth Site URL for the confirmation email. After confirmation, return to the Python site and log in.

Each request uses the signed-in user's access token. Row-level security controls ownership. A random HttpOnly cookie identifies a server-side session. Sessions expire after 24 hours or when the server restarts. Saved transactions remain in Supabase.

## Run tests

With the virtual environment active, run `python -m unittest discover -s tests`. Tests use fake account responses and make no network calls.

## Hosting

Run one persistent Python process with WebSocket support. The Dockerfile starts this process on port 8080 and accepts a host-provided PORT. Use HTTPS and set PUBLIC_ORIGIN to the exact public origin behind a reverse proxy. Forward the Host and WebSocket upgrade headers. Keep this deployment to one instance because sessions and live views are stored in memory.

```sh
docker build -t savingwise .
docker run --rm --env-file .env -p 127.0.0.1:8080:8080 savingwise
```

The migration branch opts out of Vercel Git previews. Keep production on its current branch until the Python host and real sign-in have been checked.

Inter is bundled under the SIL Open Font License in `public/Inter-LICENSE.txt`.
