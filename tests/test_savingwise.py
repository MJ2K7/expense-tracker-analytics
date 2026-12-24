import asyncio
import csv
import io
from datetime import date
from decimal import Decimal
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import cloud
from finance import (
    PERIODS,
    aggregate_rows,
    budget_entry,
    budget_progress,
    export_csv,
    money,
    month_bounds,
    sample_budgets,
    samples,
    summary,
    summary_from_aggregates,
    transaction,
)
from presentation import color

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

    async def test_date_filter_and_monthly_view_fallback(self):
        self.api.side_effect = [
            [dict(month="2026-12-01", type="expense", category="Bills", total_amount=Decimal("500"), transaction_count=2)],
            [dict(id=str(uuid4()), amount=Decimal("500"))],
            cloud.SchemaMissing("missing"),
            cloud.SchemaMissing("missing"),
        ]
        totals = await self.account.load_monthly_totals("2026-01-01", "2026-12-01")
        self.assertEqual(len(totals), 1)
        self.assertEqual(self.api.call_args_list[0].args[1], "/rest/v1/monthly_category_totals")
        self.assertEqual(
            self.api.call_args_list[0].kwargs["params"]["and"],
            "(month.gte.2026-01-01,month.lte.2026-12-01)",
        )
        rows = await self.account.load(start_date="2026-12-01", end_date="2026-12-31")
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            self.api.call_args_list[1].kwargs["params"]["and"],
            "(date.gte.2026-12-01,date.lte.2026-12-31)",
        )
        self.assertIsNone(await self.account.load_monthly_totals())
        self.assertIsNone(await self.account.load_budgets("2026-12-01"))

    async def test_budget_crud_scoping(self):
        bid = str(uuid4())
        entry = budget_entry("Food & Dining", "6500.50", "2026-12-19")
        self.api.side_effect = [
            [dict(id=bid, month="2026-12-01", category="Food & Dining", limit_amount=Decimal("6500.50"))],
            [dict(id=bid)],
        ]
        saved = await self.account.save_budget(entry)
        self.assertEqual(saved["id"], bid)
        call = self.api.call_args_list[0]
        self.assertEqual(call.args[1], "/rest/v1/monthly_budgets")
        self.assertEqual(call.kwargs["params"]["on_conflict"], "user_id,month,category")
        self.assertIn("resolution=merge-duplicates", call.kwargs["headers"]["Prefer"])
        self.assertEqual(call.kwargs["json"]["user_id"], self.uid)
        self.assertEqual(call.kwargs["json"]["month"], "2026-12-01")
        self.assertEqual(call.kwargs["json"]["limit_amount"], "6500.50")
        await self.account.remove_budget(bid)
        del_call = self.api.call_args_list[1]
        self.assertEqual(del_call.args[0], "DELETE")
        self.assertEqual(del_call.kwargs["params"]["user_id"], "eq." + self.uid)


class BudgetsAndAggregates(TestCase):
    def test_aggregate_summary_matches_raw_summary(self):
        rows = samples(NOW)
        agg = aggregate_rows(rows)
        for p in PERIODS:
            raw_res = summary(rows, p, NOW)
            agg_res = summary_from_aggregates(agg, p, NOW, tx_rows=rows)
            self.assertEqual(agg_res["totals"], raw_res["totals"])
            self.assertEqual(agg_res["groups"], raw_res["groups"])
            self.assertEqual(agg_res["trend"], raw_res["trend"])
            self.assertEqual(agg_res["rate"], raw_res["rate"])
            self.assertEqual(len(agg_res["rows"]), len(raw_res["rows"]))

    def test_budget_entry_and_progress(self):
        entry = budget_entry("Housing", "10000", "2026-01")
        self.assertEqual(entry["month"], "2026-01-01")
        self.assertEqual(entry["limit_amount"], Decimal("10000"))
        with self.assertRaises(ValueError):
            budget_entry("Unknown", "1000", "2026-01")
        with self.assertRaises(ValueError):
            budget_entry("Housing", "0", "2026-01")
        self.assertEqual(month_bounds(date(2024, 2, 1)), ("2024-02-01", "2024-02-29"))
        self.assertEqual(month_bounds(date(2026, 12, 1)), ("2026-12-01", "2026-12-31"))

        rows = samples(NOW)
        data = summary_from_aggregates(aggregate_rows(rows), PERIODS[0], NOW, tx_rows=rows)
        demo_budgets = [b for b in sample_budgets(NOW) if b["month"] == "2026-01-01"]
        prog = budget_progress(demo_budgets, data["budget_spent"], color)
        self.assertEqual(prog["over_count"], 1)
        self.assertEqual(prog["entries"][0]["category"], "Shopping")
        self.assertTrue(prog["entries"][0]["over"])
        self.assertEqual(prog["entries"][0]["bar_percent"], 100)
        self.assertEqual(prog["total_limit"], Decimal("30000"))
        self.assertEqual(prog["total_spent"], Decimal("23650"))

