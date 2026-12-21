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


async def request(method, path, token=None, **kwargs):
    if not CONFIGURED:
        raise Problem("Account access is unavailable.")
    headers = {"apikey": KEY}
    if token:
        headers.update(Authorization=f"Bearer {token}", Prefer="return=representation")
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

    async def load(self):
        rows = []
        while True:
            page = await self.records(
                "GET",
                params=dict(
                    select=FIELDS,
                    user_id="eq." + self.uid,
                    order="date.desc,id.asc",
                    limit=500,
                    offset=len(rows),
                ),
            )
            if not page:
                return rows
            rows.extend(page)
            if len(page) < 500:
                return rows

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
