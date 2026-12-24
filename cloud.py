"""Supabase Auth and PostgREST, always scoped to the signed-in user."""

import asyncio
import os
import time
from decimal import Decimal
from uuid import UUID

import httpx
from dotenv import load_dotenv

load_dotenv()
URL = (os.getenv("SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL", "")).rstrip("/")
KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv(
    "VITE_SUPABASE_PUBLISHABLE_KEY"
)
CONFIGURED = bool(
    URL.startswith("https://") and KEY and not KEY.startswith("sb_secret_")
)
FIELDS = "id,title,category,date,type,amount"


class Problem(Exception):
    pass


class Expired(Problem):
    pass


class SchemaMissing(Problem):
    pass


AGGREGATE_FIELDS = "month,type,category,total_amount,transaction_count"
BUDGET_FIELDS = "id,month,category,limit_amount"


async def request(method, path, token=None, **kwargs):
    if not CONFIGURED:
        raise Problem("Account access is unavailable.")
    extra_headers = kwargs.pop("headers", None) or {}
    headers = {"apikey": KEY}
    if token:
        headers.update(Authorization=f"Bearer {token}", Prefer="return=representation")
    headers.update(extra_headers)
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            result = await client.request(method, URL + path, headers=headers, **kwargs)
    except httpx.HTTPError:
        raise Problem("Connection interrupted. Reload to check your records.") from None
    if result.status_code == 429:
        raise Problem("Too many requests. Please try again later.")
    if not result.is_success:
        if (
            token
            and result.status_code == 401
            or "grant_type=refresh_token" in path
            and result.status_code in (400, 401)
        ):
            raise Expired("Please log in again.")
        if "/rest/v1/" in path and result.status_code == 404:
            raise SchemaMissing("Database migration required for this feature.")
        if "/rest/v1/" in path and result.content:
            body = result.text
            if "PGRST205" in body or "42P01" in body:
                raise SchemaMissing("Database migration required for this feature.")
        if "/auth/" in path and result.status_code < 500:
            raise Problem(
                "Check your email, password and email confirmation, then try again."
            )
        raise Problem("Could not reach your records. Please retry.")
    return (
        result.json(parse_float=Decimal, parse_int=Decimal) if result.content else None
    )


async def authenticate(email, password, signup):
    path = "/signup" if signup else "/token?grant_type=password"
    data = await request(
        "POST", "/auth/v1" + path, json=dict(email=email.strip(), password=password)
    )
    if signup and "access_token" not in data:
        return None
    return Account(data)


class Account:
    def __init__(self, data):
        self.lock = asyncio.Lock()
        self.uid = str(UUID(data["user"]["id"]))
        self.email = data["user"]["email"]
        self.deadline = time.monotonic() + 86400
        self.set_tokens(data)

    def set_tokens(self, data):
        self.token = data["access_token"]
        self.refresh = data["refresh_token"]
        self.renew_at = time.monotonic() + int(data["expires_in"]) - 60

    @property
    def active(self):
        return time.monotonic() < self.deadline

    async def access(self):
        async with self.lock:
            if not self.active:
                raise Expired("Please log in again.")
            if time.monotonic() >= self.renew_at:
                data = await request(
                    "POST",
                    "/auth/v1/token?grant_type=refresh_token",
                    json={"refresh_token": self.refresh},
                )
                if data["user"]["id"] != self.uid:
                    raise Expired("Please log in again.")
                self.set_tokens(data)
            return self.token

    async def logout(self):
        async with self.lock:
            self.deadline = 0
            await request("POST", "/auth/v1/logout?scope=local", self.token)

    async def records(self, method, **kwargs):
        return await request(
            method, "/rest/v1/transactions", await self.access(), **kwargs
        )

    async def load(self, start_date=None, end_date=None):
        rows = []
        while True:
            params = dict(
                select=FIELDS,
                user_id="eq." + self.uid,
                order="date.desc,id.asc",
                limit=500,
                offset=len(rows),
            )
            if start_date and end_date:
                params["and"] = f"(date.gte.{start_date},date.lte.{end_date})"
            elif start_date:
                params["date"] = f"gte.{start_date}"
            elif end_date:
                params["date"] = f"lte.{end_date}"
            page = await self.records("GET", params=params)
            if not page:
                return rows
            rows.extend(page)
            if len(page) < 500:
                return rows

    async def load_monthly_totals(self, start_month=None, end_month=None):
        """Load aggregated rows from public.monthly_category_totals view.

        Returns None when the view has not been created yet so callers can fall back.
        """
        rows = []
        try:
            while True:
                params = dict(
                    select=AGGREGATE_FIELDS,
                    user_id="eq." + self.uid,
                    order="month.asc,type.asc,category.asc",
                    limit=1000,
                    offset=len(rows),
                )
                if start_month and end_month:
                    params["and"] = f"(month.gte.{start_month},month.lte.{end_month})"
                elif start_month:
                    params["month"] = f"gte.{start_month}"
                elif end_month:
                    params["month"] = f"lte.{end_month}"
                page = await request(
                    "GET",
                    "/rest/v1/monthly_category_totals",
                    await self.access(),
                    params=params,
                )
                if not page:
                    return rows
                rows.extend(page)
                if len(page) < 1000:
                    return rows
        except SchemaMissing:
            return None

    async def load_budgets(self, month_iso):
        """Load monthly budgets for one month. Returns None if table is missing."""
        try:
            return await request(
                "GET",
                "/rest/v1/monthly_budgets",
                await self.access(),
                params=dict(
                    select=BUDGET_FIELDS,
                    user_id="eq." + self.uid,
                    month="eq." + month_iso,
                    order="category.asc",
                ),
            )
        except SchemaMissing:
            return None

    async def save_budget(self, budget):
        """Create or update a monthly category budget for the signed-in user."""
        payload = dict(
            user_id=self.uid,
            month=budget["month"],
            category=budget["category"],
            limit_amount=str(budget["limit_amount"]),
        )
        result = await request(
            "POST",
            "/rest/v1/monthly_budgets",
            await self.access(),
            params={"on_conflict": "user_id,month,category", "select": BUDGET_FIELDS},
            headers={"Prefer": "return=representation,resolution=merge-duplicates"},
            json=payload,
        )
        return result[0]

    async def remove_budget(self, budget_id):
        """Delete a monthly budget owned by the signed-in user."""
        result = await request(
            "DELETE",
            "/rest/v1/monthly_budgets",
            await self.access(),
            params=dict(
                id="eq." + str(UUID(budget_id)), user_id="eq." + self.uid, select="id"
            ),
        )
        if not result:
            raise Problem("Budget not found. Refresh your dashboard.")

    async def add(self, tx):
        payload = dict(tx, user_id=self.uid, amount=str(tx["amount"]))
        result = await self.records("POST", params={"select": FIELDS}, json=payload)
        return result[0]

    async def remove(self, row_id):
        result = await self.records(
            "DELETE",
            params=dict(
                id="eq." + str(UUID(row_id)), user_id="eq." + self.uid, select="id"
            ),
        )
        if not result:
            raise Problem("Entry not found. Refresh your dashboard.")
