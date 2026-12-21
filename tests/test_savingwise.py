import asyncio
import csv
import io
from datetime import date
from decimal import Decimal
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import cloud
from finance import PERIODS, export_csv, money, samples, summary, transaction

NOW = date(2026, 1, 3)


class Ledger(TestCase):
    def test_year_boundary(self):
        rows = samples(NOW)
        current, previous, full = [summary(rows, p, NOW) for p in PERIODS]
        self.assertEqual(current["totals"], (44850, 68500, 23650))
        self.assertEqual(current["rate"], 65)
        self.assertEqual(previous["trend"][-1], ("Dec", 24400, 55100, 30700))
        self.assertEqual(len(full["rows"]), 84)
        self.assertEqual(sum(v for _, v in current["groups"]), 23650)
        self.assertEqual(len(current["trend"]), 12)

    def test_decimal_and_currency(self):
        entries = [
            transaction("Chai", value, "Other", NOW.isoformat(), "expense")
            for value in ("0.10", "0.20")
        ]
        data = summary(entries, PERIODS[0], NOW)
        self.assertIsNone(data["rate"])
        self.assertEqual(money(data["totals"][0]), "-₹0.30")
        self.assertEqual(money(12345678), "₹1,23,45,678")

    def test_validation(self):
        for value in ("0", "-1", "NaN", "12.123", "10000000000", "1e5"):
            with self.assertRaises(ValueError):
                transaction("Ticket", value, "Transport", "2026-01-02", "expense")
        with self.assertRaises(ValueError):
            transaction("Rent", "500", "Housing", "2026-02-30", "expense")

    def test_export(self):
        row = transaction('  =cmd,"x"', "10.30", "Bills", "2026-01-01", "income")
        stream = io.StringIO(export_csv([row]).decode("utf-8-sig"))
        self.assertEqual(
            list(csv.reader(stream))[1],
            ['\'=cmd,"x"', "Income", "2026-01-01", "income", "10.30"],
        )


class Accounts(IsolatedAsyncioTestCase):
    def setUp(self):
        self.uid = str(uuid4())
        self.tokens = dict(
            user=dict(id=self.uid, email="demo@example.org"),
            access_token="access",
            refresh_token="refresh",
            expires_in=3600,
        )
        self.account = cloud.Account(self.tokens)
        self.api = AsyncMock()
        mock = patch.object(cloud, "request", self.api)
        mock.start()
        self.addCleanup(mock.stop)

    async def test_signup_confirmation(self):
        self.api.return_value = {"id": self.uid}
        self.assertIsNone(await cloud.authenticate("demo@example.org", "example", True))
        self.assertEqual(self.api.call_args.args[1], "/auth/v1/signup")

    async def test_rotate_once_across_tabs(self):
        self.account.renew_at = 0
        self.api.return_value = dict(self.tokens, access_token="new")
        result = await asyncio.gather(self.account.access(), self.account.access())
        self.assertEqual(result, ["new", "new"])
        self.api.assert_awaited_once()

    async def test_logout_blocks_access(self):
        await self.account.logout()
        with self.assertRaises(cloud.Expired):
            await self.account.load()

    async def test_owner_and_pagination(self):
        row = dict(id=str(uuid4()), amount=Decimal("12.20"))
        self.api.side_effect = [[row] * 500, [row], [row], [row]]
        self.assertEqual(len(await self.account.load()), 501)
        self.assertEqual(self.api.call_args.kwargs["params"]["offset"], 500)
        await self.account.add(dict(amount=row["amount"], user_id="incorrect"))
        self.assertEqual(
            self.api.call_args.kwargs["json"], dict(user_id=self.uid, amount="12.20")
        )
        await self.account.remove(row["id"])
        for call in self.api.call_args_list:
            self.assertEqual(call.args[2], "access")
            if call.args[0] != "POST":
                self.assertEqual(call.kwargs["params"]["user_id"], "eq." + self.uid)
