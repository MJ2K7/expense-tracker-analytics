from datetime import date
from uuid import uuid4

from nicegui import ui

from cloud import Expired, Problem
from finance import (
    CATEGORIES,
    PERIODS,
    export_csv,
    money,
    samples,
    summary,
    today,
    transaction,
)
from views import TextElement, block, button, color, insights, render, tabs

ICONS = dict(
    zip(
        CATEGORIES,
        "restaurant directions_bus shopping_bag home receipt local_hospital school movie wallet".split(),
    )
)
VALUE = "e => emit(e.target.value)"


class Dashboard:
    """One ledger view per connected browser tab, including disposable demo state."""

    def __init__(self, account, motion):
        self.account = account
        self.motion = motion
        self.rows = [] if account else samples(today())
        self.period = PERIODS[0]
        self.query = ""
        self.kind = "All"
        self.busy = False

    def valid(self):
        if self.account and not self.account.active:
            ui.navigate.to("/login")
            return False
        return True

    def page(self):
        with block("dashboard"):
            render("header", account=self.account)
            self.main = block("wrap", "main").props("id=overview")
            self.dialog = ui.dialog().props("persistent")
        if self.account:
            with self.main:
                ui.label("Loading your transactions…").classes("surface empty")
            ui.timer(0.01, self.load, once=True)
            ui.timer(30, self.valid)
        else:
            self.build()

    async def load(self):
        if self.busy:
            return
        self.busy = True
        try:
            self.rows = await self.account.load()
        except Expired:
            self.account.deadline = 0
            ui.navigate.to("/login")
        except Problem:
            self.main.clear()
            with self.main, block("surface empty"):
                ui.label("We couldn’t load your transactions.")
                button("Retry", self.load, "action secondary")
        else:
            self.build()
        finally:
            self.busy = False

    def build(self):
        self.main.clear()
        with self.main:
            if not self.account:
                with block("notice"):
                    ui.label("Live demo").classes("demo-label")
                    ui.label("Sample data only. Changes reset when you leave.")
            with block("row heading"):
                TextElement(tag="h1", text="Overview")
                with block("actions"):
                    self.period_box = block()
                    button("Add transaction", self.popup, "action primary", "add")
            self.charts = block("surface")
            with block("records surface", "section").props("id=transactions"):
                with block("row"):
                    TextElement(tag="h2", text="Transactions")
                    self.download = button(
                        "Export CSV", self.export, "action secondary", "download"
                    )
                    self.download.props('title="Export all transactions"')
                with block("row tools"):
                    render("search").on("input", self.search, js_handler=VALUE)
                    tabs(["All", "Expense", "Income"], self.kind, self.filter)
                self.table = block()
            self.refresh()

    def export(self):
        if self.valid() and self.rows:
            ui.download(
                export_csv(self.rows), "savingwise-transactions.csv", "text/csv"
            )

    def change_period(self, e):
        if e.args in PERIODS:
            self.period = e.args
            self.refresh()

    def refresh(self):
        if not self.valid():
            return
        self.period_box.clear()
        with self.period_box:
            render("period", current=self.period, periods=PERIODS).on(
                "change", self.change_period, js_handler=VALUE
            )
        self.download.props(remove="disabled") if self.rows else self.download.props(
            "disabled"
        )
        self.data = summary(self.rows, self.period, today())
        self.charts.clear()
        with self.charts:
            insights(self.data, self.motion)
        self.show_rows()

    def search(self, e):
        self.query = e.args.strip().casefold()
        self.show_rows()

    def filter(self, kind):
        self.kind = kind
        self.show_rows()

    def show_rows(self, count=50):
        if not self.valid():
            return
        visible = [
            row
            for row in self.data["rows"]
            if (self.kind == "All" or row["type"] == self.kind.lower())
            and self.query in (row["title"] + " " + row["category"]).casefold()
        ]
        page = []
        for row in visible[:count]:
            cat = row["category"]
            income = row["type"] == "income"
            page.append(
                dict(
                    row,
                    color="#49e2b0" if income else color(cat),
                    icon="payments" if income else ICONS.get(cat, "wallet"),
                    day=date.fromisoformat(row["date"]).strftime("%d %b %Y"),
                )
            )
        self.table.clear()
        with self.table:
            render("records", page=page, total=len(self.data["rows"])).on(
                "click",
                self.confirm,
                js_handler="e => {const b=e.target.closest('[data-remove]'); if(b) emit(b.dataset.remove)}",
            )
            if len(visible) > count:
                button(
                    "Show more", lambda: self.show_rows(count + 50), "action secondary"
                )

    def confirm(self, e):
        row = next((r for r in self.rows if r["id"] == e.args), None)
        if row:
            self.popup(row)

    def popup(self, row=None):
        if self.busy or not self.valid():
            return
        self.dialog.clear()
        kind = "expense"

        def switch(label):
            nonlocal kind
            kind = label.lower()
            form.classes(add=kind, remove="income expense")

        async def save(e):
            if self.busy or not self.valid():
                return
            self.busy = True
            submit.props("disabled")
            try:
                if row:
                    if self.account:
                        await self.account.remove(row["id"])
                    self.rows.remove(row)
                else:
                    tx = transaction(
                        e.args["title"],
                        e.args["amount"],
                        e.args["category"],
                        e.args["day"],
                        kind,
                    )
                    entry = (
                        await self.account.add(tx)
                        if self.account
                        else dict(tx, id=str(uuid4()))
                    )
                    self.rows.insert(0, entry)
                    self.rows.sort(key=lambda r: r["date"], reverse=True)
            except Expired:
                self.account.deadline = 0
                ui.navigate.to("/login")
            except (ValueError, Problem) as exc:
                error.set_text(str(exc))
            else:
                self.dialog.close()
                self.refresh()
                ui.notify("Transaction deleted" if row else "Transaction saved")
            finally:
                self.busy = False
                submit.props(remove="disabled")

        def close():
            if not self.busy:
                self.dialog.close()

        with self.dialog, block("modal surface"), block("modal-inner"):
            with block("row"):
                TextElement(
                    tag="h2", text="Delete transaction?" if row else "Add transaction"
                )
                button("", close, "icon", "close").props("aria-label=Close")
            if row:
                ui.label(
                    f"Remove “{row['title']}” for {money(row['amount'])}? This action is permanent."
                )
                error = ui.label("").props("role=alert")
                with block("actions"):
                    button("Cancel", close, "action secondary")
                    submit = button("Delete", save, "action danger")
            else:
                with block("expense", "form") as form:
                    form.on(
                        "submit.prevent",
                        save,
                        js_handler="e => emit(Object.fromEntries(new FormData(e.target)))",
                    )
                    with block("type"):
                        tabs(["Expense", "Income"], "Expense", switch)
                    render("entry", categories=CATEGORIES, day=today())
                    error = ui.label("").props("role=alert")
                    submit = (
                        TextElement(tag="button", text="Save transaction")
                        .classes("action primary")
                        .props("type=submit")
                    )
        self.dialog.open()
