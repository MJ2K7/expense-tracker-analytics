"""Savingwise ledger calculations. Decimal rupees throughout."""

import csv
import io
import re
from collections import defaultdict
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

CATEGORIES = [
    "Food & Dining",
    "Transport",
    "Shopping",
    "Housing",
    "Bills",
    "Health",
    "Education",
    "Entertainment",
    "Other",
]
COLORS = [
    "#a68bff",
    "#62bcff",
    "#ff80b8",
    "#ffaf61",
    "#47e4b4",
    "#fb737f",
    "#81dcff",
    "#d99bff",
    "#8e94b6",
]
PERIODS = ["This month", "Last month", "All time"]


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


def month(now, offset):
    year, index = divmod(now.month - 1 + offset, 12)
    return date(now.year + year, index + 1, 1)


def money(value):
    whole, _, paise = format(abs(value), ".2f").partition(".")
    groups = [whole[-3:]]
    whole = whole[:-3]
    while whole:
        groups.insert(0, whole[-2:])
        whole = whole[:-2]
    return (
        ("-₹" if value < 0 else "₹")
        + ",".join(groups)
        + ("." + paise if paise != "00" else "")
    )


def transaction(title, amount, category, day, kind):
    title = title.strip()
    if not 1 <= len(title) <= 70 or "\0" in title:
        raise ValueError("Enter a description of up to 70 characters.")
    if (
        not re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,2})?", amount)
        or Decimal(amount) <= 0
    ):
        raise ValueError("Enter a positive amount with up to two decimal places.")
    if kind == "income":
        category = "Income"
    elif kind != "expense" or category not in CATEGORIES:
        raise ValueError("Select a category.")
    try:
        when = date.fromisoformat(day)
    except ValueError:
        raise ValueError("Select a valid date.") from None
    return dict(
        title=title,
        amount=Decimal(amount),
        category=category,
        date=when.isoformat(),
        type=kind,
    )


def summary(rows, period, now):
    end = -1 if period == PERIODS[1] else 0
    months = [month(now, i + end) for i in range(-11, 1)]
    monthly = defaultdict(lambda: [Decimal(0), Decimal(0)])
    groups = defaultdict(Decimal)
    selected = []
    income = expenses = Decimal(0)
    for row in rows:
        key = row["date"][:7]
        expense = row["type"] == "expense"
        amount = row["amount"]
        monthly[key][int(expense)] += amount
        if period != PERIODS[2] and key != months[-1].isoformat()[:7]:
            continue
        selected.append(row)
        if expense:
            expenses += amount
            groups[row["category"]] += amount
        else:
            income += amount
    trend = []
    for m in months:
        inc, out = monthly[m.isoformat()[:7]]
        trend.append((m.strftime("%b"), inc - out, inc, out))
    rate = (
        ((income - expenses) * 100 / income).quantize(
            Decimal(1), rounding=ROUND_HALF_UP
        )
        if income
        else None
    )
    return dict(
        rows=selected,
        trend=trend,
        totals=(income - expenses, income, expenses),
        groups=sorted(groups.items(), key=lambda p: -p[1]),
        rate=rate,
    )


def samples(now):
    history = [
        (30000, 18200),
        (33600, 16300),
        (31200, 18600),
        (41800, 22900),
        (36000, 19200),
        (45200, 23100),
        (39000, 25800),
        (52500, 28700),
        (48000, 22800),
        (58900, 27400),
        (55100, 30700),
        (68500, 23650),
    ]
    rows = []
    for i, (income, expense) in enumerate(history):
        items = [("Salary", "Income", income)]
        for name, category, percent in [
            ("Apartment rent", "Housing", 35),
            ("Weekly groceries", "Food & Dining", 22),
            ("Metro pass", "Transport", 12),
            ("New headphones", "Shopping", 15),
            ("Electricity", "Bills", 10),
        ]:
            items.append((name, category, (expense * percent + 50) // 100))
        items.append(
            ("Cafe lunch", "Food & Dining", expense - sum(x[2] for x in items[1:]))
        )
        for j, (title, category, value) in enumerate(items):
            day = min(now, month(now, i - 11).replace(day=1 + j * 3))
            rows.append(
                dict(
                    id=f"sample-{i}-{j}",
                    title=title,
                    category=category,
                    amount=Decimal(value),
                    date=day.isoformat(),
                    type="expense" if j else "income",
                )
            )
    return rows[::-1]


def export_csv(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
    fields = ["Title", "Category", "Date", "Type", "Amount"]
    writer.writerow(fields)
    for row in rows:
        values = (str(row[key.lower()]) for key in fields)
        writer.writerow(
            "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v
            for v in values
        )
    return stream.getvalue().encode("utf-8-sig")
