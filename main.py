"""Savingwise on ASGI. Any worker can handle the next browser request."""

import json
import os
from datetime import date
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape

import cloud
from finance import (
    CATEGORIES,
    PERIODS,
    aggregate_rows,
    budget_entry,
    budget_progress,
    export_csv,
    money,
    month,
    month_bounds,
    sample_budgets,
    samples,
    summary,
    summary_from_aggregates,
    today,
    transaction,
)
from presentation import color, plot, stat_cards

ROOT = Path(__file__).resolve().parent
templates = Environment(
    loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape()
)
templates.globals.update(money=money, web=True, periods=PERIODS, categories=CATEGORIES)
app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
if not os.getenv("VERCEL"):
    app.mount("/static", StaticFiles(directory=ROOT / "public/static"), name="static")


def page(view, **context):
    return HTMLResponse(templates.get_template("web.html").render(view=view, **context))


def redirect(location):
    return RedirectResponse(location, 303)


def cookie_names(req):
    secure = bool(os.getenv("VERCEL") or req.url.scheme == "https")
    return [("__Host-" if secure else "") + "sw_" + n for n in ("access", "refresh")]


@app.middleware("http")
async def protect(req: Request, call_next):
    if req.method == "POST":
        expected = (
            os.getenv("PUBLIC_ORIGIN")
            or ("https://" if os.getenv("VERCEL") else req.url.scheme + "://")
            + req.url.netloc
        )
        if req.headers.get("origin") != expected.rstrip("/"):
            return Response("Please open Savingwise again and retry.", 403)
    resp = await call_next(req)
    if not req.url.path.startswith("/static/"):
        resp.headers.update(
            {
                "Cache-Control": "private, no-store",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "same-origin",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'; base-uri 'none'",
            }
        )
    if hasattr(req.state, "session"):
        account = req.state.session
        for name, value in zip(
            cookie_names(req), (account.token, account.refresh) if account else ("", "")
        ):
            resp.set_cookie(
                name,
                value,
                max_age=86400 if account else 0,
                httponly=True,
                secure=name.startswith("__Host-"),
                samesite="lax",
                path="/",
            )
    return resp


async def session(req):
    token, refresh = [req.cookies.get(k) for k in cookie_names(req)]
    if not token or not refresh:
        return None
    # Supabase verifies the token and supplies the user ID on every request.
    try:
        user = await cloud.request("GET", "/auth/v1/user", token)
    except cloud.Expired:
        try:
            data = await cloud.request(
                "POST",
                "/auth/v1/token?grant_type=refresh_token",
                json={"refresh_token": refresh},
            )
        except cloud.Expired:
            req.state.session = None
            return None
        req.state.session = cloud.Account(data)
        return req.state.session
    return cloud.Account(
        dict(user=user, access_token=token, refresh_token=refresh, expires_in=3600)
    )


@app.exception_handler(cloud.Problem)
async def problem(req, exc):
    if isinstance(exc, cloud.Expired):
        req.state.session = None
        return redirect("/login")
    return page("retry", message=str(exc))


@app.get("/healthz")
def health():
    return {"app": "savingwise", "runtime": "python", "accounts": cloud.CONFIGURED}


@app.get("/")
def home(req: Request):
    if all(req.cookies.get(k) for k in cookie_names(req)):
        return redirect("/dashboard")
    now = today()
    return page("home", year=now.year, **charts(summary(samples(now), PERIODS[0], now)))


@app.get("/login")
@app.get("/signup")
def auth(req: Request, sent: bool = False):
    return page(
        "auth", signup=req.url.path == "/signup", sent=sent, configured=cloud.CONFIGURED
    )


@app.post("/account/login")
@app.post("/account/signup")
async def login(req: Request):
    form = await req.form()
    signup = req.url.path.endswith("/signup")
    email, password = form.get("email", ""), form.get("password", "")
    try:
        if not (
            isinstance(email, str)
            and isinstance(password, str)
            and 0 < len(email) <= 254
            and 6 <= len(password) <= 256
        ):
            raise cloud.Problem("Check your email and password.")
        account = await cloud.authenticate(email, password, signup)
    except cloud.Problem as exc:
        return page(
            "auth",
            signup=signup,
            sent=False,
            configured=cloud.CONFIGURED,
            error=str(exc),
        )
    if not account:
        return redirect("/signup?sent=1")
    req.state.session = account
    return redirect("/dashboard")


@app.post("/logout")
async def logout(req: Request):
    try:
        account = await session(req)
        if account:
            await account.logout()
    except cloud.Problem:
        pass
    req.state.session = None
    return redirect("/")


def charts(data):
    groups = []
    start = 0
    for name, amount in data["groups"]:
        length = float(amount / data["totals"][2]) * 360
        groups.append((name, money(amount), color(name), start, length))
        start += length
    return dict(
        cards=stat_cards(data),
        plots=[plot(data["trend"][-n:]) for n in (3, 6, 12)],
        groups=groups,
        rate=data["rate"],
    )


def demo_rows(raw, now):
    if not raw:
        return samples(now)
    # Demo entries are untrusted browser state. They never go to the cloud.
    if len(raw) > 500000:
        raise ValueError
    items = json.loads(raw)
    if not isinstance(items, list) or len(items) > 1000:
        raise ValueError
    return [
        dict(
            transaction(r["title"], r["amount"], r["category"], r["date"], r["type"]),
            id=str(uuid4()),
        )
        for r in items
    ]


def demo_budgets(raw, now):
    if not raw:
        return sample_budgets(now)
    # Demo budgets are untrusted browser state. They never go to the cloud.
    if len(raw) > 50000:
        raise ValueError
    items = json.loads(raw)
    if not isinstance(items, list) or len(items) > 200:
        raise ValueError
    return [
        dict(
            budget_entry(b["category"], b["limit_amount"], b["month"]),
            id=str(b.get("id") or uuid4()),
        )
        for b in items
    ]


@app.api_route("/dashboard", methods=["GET", "POST"])
@app.api_route("/demo", methods=["GET", "POST"])
async def dashboard(req: Request):
    now = today()
    demo = req.url.path == "/demo"
    account = None if demo else await session(req)
    if not demo and not account:
        return redirect("/login")
    form = await req.form() if req.method == "POST" else req.query_params
    period = form.get("period")
    if period not in PERIODS:
        period = PERIODS[0]
    target_month = month(now, -1 if period == PERIODS[1] else 0)
    budget_month = target_month.isoformat()
    budget_label = target_month.strftime("%B %Y")
    action = form.get("action") if req.method == "POST" else None
    demo_budget_list = []
    if demo:
        try:
            rows = demo_rows(form.get("rows") if action else None, now)
            demo_budget_list = demo_budgets(
                form.get("budgets") if action else None, now
            )
        except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
            return redirect("/demo")
    error = ""
    try:
        if action == "add":
            tx = transaction(
                *(
                    str(form.get(k, ""))
                    for k in ("title", "amount", "category", "day", "kind")
                )
            )
            if demo:
                if len(rows) >= 1000:
                    raise ValueError("The demo is full. Reload to reset it.")
                rows.insert(0, dict(tx, id=str(uuid4())))
            else:
                await account.add(tx)
        if action == "delete":
            if demo:
                index = int(form.get("index", "-1"))
                if 0 <= index < len(rows):
                    rows.pop(index)
            else:
                await account.remove(str(UUID(str(form.get("id")))))
        if action == "budget_save":
            entry = budget_entry(
                str(form.get("category", "")),
                str(form.get("amount", "")),
                str(form.get("budget_month", "") or budget_month),
            )
            if demo:
                updated = False
                for existing in demo_budget_list:
                    if (
                        existing["month"] == entry["month"]
                        and existing["category"] == entry["category"]
                    ):
                        existing["limit_amount"] = entry["limit_amount"]
                        updated = True
                        break
                if not updated:
                    if len(demo_budget_list) >= 200:
                        raise ValueError("Too many demo budgets. Reload to reset.")
                    demo_budget_list.append(dict(entry, id=str(uuid4())))
            else:
                try:
                    await account.save_budget(entry)
                except cloud.SchemaMissing:
                    raise ValueError(
                        "Monthly budgets need the latest Supabase SQL migration first."
                    ) from None
        if action == "budget_delete":
            budget_id = str(form.get("budget_id", ""))
            if demo:
                demo_budget_list = [
                    b for b in demo_budget_list if str(b.get("id")) != budget_id
                ]
            else:
                try:
                    await account.remove_budget(str(UUID(budget_id)))
                except cloud.SchemaMissing:
                    raise ValueError(
                        "Monthly budgets need the latest Supabase SQL migration first."
                    ) from None
        if not demo and action in ("add", "delete"):
            return redirect("/dashboard?period=" + period.replace(" ", "+"))
        if not demo and action in ("budget_save", "budget_delete"):
            return redirect("/dashboard?period=" + period.replace(" ", "+") + "#budgets")
    except ValueError as exc:
        error = str(exc)

    if action == "csv":
        export_rows = rows if demo else await account.load()
        return Response(
            export_csv(export_rows),
            media_type="text/csv",
            headers={
                "Content-Disposition": 'attachment; filename="savingwise-transactions.csv"'
            },
        )

    used_view = False
    if demo:
        rows.sort(key=lambda r: r["date"], reverse=True)
        data = summary_from_aggregates(aggregate_rows(rows), period, now, tx_rows=rows)
        budgets_available = True
        month_budgets = [b for b in demo_budget_list if b["month"] == budget_month]
    else:
        chart_start = None if period == PERIODS[2] else month(target_month, -11).isoformat()
        chart_end = None if period == PERIODS[2] else budget_month
        agg_rows = await account.load_monthly_totals(
            start_month=chart_start, end_month=chart_end
        )
        if agg_rows is not None:
            used_view = True
            start_date, end_date = (
                (None, None) if period == PERIODS[2] else month_bounds(target_month)
            )
            rows = await account.load(start_date=start_date, end_date=end_date)
            rows.sort(key=lambda r: r["date"], reverse=True)
            data = summary_from_aggregates(agg_rows, period, now, tx_rows=rows)
        else:
            rows = await account.load()
            rows.sort(key=lambda r: r["date"], reverse=True)
            data = summary_from_aggregates(
                aggregate_rows(rows), period, now, tx_rows=rows
            )
        loaded_budgets = await account.load_budgets(budget_month)
        budgets_available = loaded_budgets is not None
        month_budgets = loaded_budgets or []

    budget_summary = budget_progress(month_budgets, data["budget_spent"], color)
    listing = [
        dict(
            r,
            idx=i,
            day=date.fromisoformat(r["date"]).strftime("%d %b %Y"),
            color="#49e2b0" if r["type"] == "income" else color(r["category"]),
        )
        for i, r in enumerate(rows)
    ]
    selected = {r["id"] for r in data["rows"]}
    return page(
        "dashboard",
        account=account,
        day=now.isoformat(),
        current=period,
        page=[r for r in listing if r["id"] in selected],
        total=len(data["rows"]),
        error=error,
        has_rows=bool(rows) or any(r[2] or r[3] for r in data["trend"]),
        raw=json.dumps(rows, default=str, ensure_ascii=False) if demo else None,
        raw_budgets=(
            json.dumps(demo_budget_list, default=str, ensure_ascii=False)
            if demo
            else None
        ),
        budgets=budget_summary,
        budget_month=budget_month,
        budget_label=budget_label,
        budgets_available=budgets_available,
        used_view=used_view,
        **charts(data),
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8080"))
    )
