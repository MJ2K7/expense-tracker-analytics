"""Run with python desktop.py. One process owns NiceGUI and all short-lived sessions."""

import os
from secrets import token_urlsafe
from typing import Literal

from fastapi import Request
from fastapi.responses import RedirectResponse
from nicegui import app, ui

import cloud
from dashboard import Dashboard
from finance import PERIODS, samples, summary, today
from views import ROOT, block, insights, render

app.add_static_files("/static", ROOT / "public/static")
sessions: dict[str, cloud.Account] = {}
COOKIE = "savingwise_session"
ui.add_head_html(
    "".join(
        f'<link rel="stylesheet" href="/static/{name}.css">'
        for name in ("styles", "dashboard", "responsive", "layout")
    ),
    shared=True,
)
ui.add_head_html('<script src="/static/browser.js" defer></script>', shared=True)


@app.middleware("http")
async def protect(request: Request, call_next):
    response = await call_next(request)
    if not request.url.path.startswith(("/static/", "/_nicegui/")):
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "same-origin",
            }
        )
    return response


def prune():
    for key, account in list(sessions.items()):
        if not account.active:
            sessions.pop(key, None)


app.timer(300, prune)


def account_for(request):
    account = sessions.get(request.cookies.get(COOKIE))
    return account if account and account.active else None


def same_origin(request):
    expected = os.getenv("PUBLIC_ORIGIN") or str(request.base_url)
    return request.headers.get("origin") == expected.rstrip("/")


def redirect(path):
    return RedirectResponse(path, status_code=303)


@app.post("/account/{mode}")
async def sign_in(request: Request, mode: Literal["login", "signup"]):
    if not same_origin(request):
        return redirect("/login?error=origin")
    form = await request.form()
    email, password = form.get("email", ""), form.get("password", "")
    if not (
        isinstance(email, str)
        and isinstance(password, str)
        and 0 < len(email) <= 254
        and 6 <= len(password) <= 256
    ):
        return redirect(f"/{mode}?error=invalid")
    try:
        account = await cloud.authenticate(email, password, mode == "signup")
    except cloud.Problem:
        return redirect(f"/{mode}?error=invalid")
    if not account:
        return redirect("/signup?sent=1")
    old = sessions.pop(request.cookies.get(COOKIE), None)
    if old:
        old.deadline = 0
    key = token_urlsafe(32)
    sessions[key] = account
    response = redirect("/dashboard")
    secure = request.headers["origin"].startswith("https://")
    response.set_cookie(
        COOKIE, key, max_age=86400, httponly=True, secure=secure, samesite="lax"
    )
    return response


@app.post("/logout")
async def logout(request: Request):
    if not same_origin(request):
        return redirect("/dashboard")
    account = sessions.pop(request.cookies.get(COOKIE), None)
    if account:
        try:
            await account.logout()
        except cloud.Problem:
            pass  # The local session is closed even when Supabase is unreachable.
    response = redirect("/")
    response.delete_cookie(COOKIE)
    return response


async def motion():
    await ui.context.client.connected()
    return await ui.run_javascript(
        "!matchMedia('(prefers-reduced-motion: reduce)').matches", timeout=10
    )


@ui.page("/")
async def home(request: Request):
    if account_for(request):
        return redirect("/dashboard")
    now = today()
    with block("landing").props("id=home"):
        render("hero")
        with block("preview wrap surface", "section").props(
            'id=features aria-label="Dashboard preview"'
        ):
            chart_area = block()
            with block("preview-bottom"):
                ui.label("Explore with sample data")
                ui.link("Open full demo ↗", "/demo")
        render("learn", year=now.year)
    animate = await motion()
    with chart_area:
        insights(summary(samples(now), PERIODS[0], now), animate, preview=True)


@ui.page("/login")
@ui.page("/signup")
def auth(request: Request, sent: bool = False, error: str = ""):
    if account_for(request):
        return redirect("/dashboard")
    messages = {
        "invalid": "Check your email, password and confirmation, then try again.",
        "origin": "This site address is not configured for sign-in.",
    }
    render(
        "auth",
        signup=request.url.path == "/signup",
        sent=sent,
        configured=cloud.CONFIGURED,
        error=messages.get(error),
    )


@ui.page("/demo")
@ui.page("/dashboard")
async def dashboard(request: Request):
    account = account_for(request) if request.url.path == "/dashboard" else None
    if not account and request.url.path == "/dashboard":
        return redirect("/login")
    Dashboard(account, await motion()).page()


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="Savingwise • Expense tracker",
        favicon=ROOT / "public/static/mark.svg",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8080")),
        reload=False,
        show=False,
        tailwind=False,
        dark=None,
        show_welcome_message=False,
    )
