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


def month_bounds(target_month):
    """Return inclusive ISO start and end dates for a given month start date."""
    start = date(target_month.year, target_month.month, 1)
    next_month = month(start, 1)
    end = date.fromordinal(next_month.toordinal() - 1)
    return start.isoformat(), end.isoformat()


def budget_entry(category, amount, month_value):
    """Validate and normalize a monthly category budget entry."""
    if category not in CATEGORIES:
        raise ValueError("Select a category.")
    amount_text = str(amount).strip()
    if (
        not re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,2})?", amount_text)
        or Decimal(amount_text) <= 0
    ):
        raise ValueError("Enter a positive budget limit with up to two decimal places.")
    try:
        raw_month = str(month_value).strip()
        if len(raw_month) == 7:
            raw_month += "-01"
        parsed = date.fromisoformat(raw_month)
    except ValueError:
        raise ValueError("Select a valid month.") from None
    normalized = date(parsed.year, parsed.month, 1).isoformat()
    return dict(
        category=category,
        limit_amount=Decimal(amount_text),
        month=normalized,
    )


def aggregate_rows(rows):
    """Aggregate raw transaction rows into monthly_category_totals shape."""
    buckets = defaultdict(lambda: [Decimal(0), 0])
    for row in rows:
        key = (row["date"][:7] + "-01", row["type"], row["category"])
        buckets[key][0] += row["amount"]
        buckets[key][1] += 1
    return [
        dict(
            month=m,
            type=kind,
            category=cat,
            total_amount=total,
            transaction_count=count,
        )
        for (m, kind, cat), (total, count) in sorted(buckets.items())
    ]


def summary_from_aggregates(agg_rows, period, now, tx_rows=None):
    """Build dashboard summary dict from monthly_category_totals view rows."""
    end = -1 if period == PERIODS[1] else 0
    months = [month(now, i + end) for i in range(-11, 1)]
    active_key = months[-1].isoformat()[:7]
    budget_month = months[-1].isoformat()
    monthly = defaultdict(lambda: [Decimal(0), Decimal(0)])
    groups = defaultdict(Decimal)
    budget_spent = defaultdict(Decimal)
    income = expenses = Decimal(0)
    for row in agg_rows:
        key = str(row["month"])[:7]
        expense = row["type"] == "expense"
        amount = Decimal(str(row["total_amount"]))
        monthly[key][int(expense)] += amount
        if expense and key == active_key:
            budget_spent[row["category"]] += amount
        if period != PERIODS[2] and key != active_key:
            continue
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
    selected = []
    if tx_rows is not None:
        if period == PERIODS[2]:
            selected = list(tx_rows)
        else:
            selected = [r for r in tx_rows if r["date"][:7] == active_key]
    return dict(
        rows=selected,
        trend=trend,
        totals=(income - expenses, income, expenses),
        groups=sorted(groups.items(), key=lambda p: -p[1]),
        rate=rate,
        budget_month=budget_month,
        budget_spent=dict(budget_spent),
    )


def budget_progress(budgets, spent_by_category, color_fn):
    """Compute per-category and overall monthly budget progress."""
    items = []
    total_limit = Decimal(0)
    total_spent = Decimal(0)
    over_count = 0
    for row in budgets:
        cat = row["category"]
        limit_amount = Decimal(str(row["limit_amount"]))
        spent = Decimal(str(spent_by_category.get(cat, 0)))
        remaining = limit_amount - spent
        raw_pct = (
            ((spent * 100) / limit_amount).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            if limit_amount > 0
            else Decimal(0)
        )
        over = spent > limit_amount
        near = not over and raw_pct >= 80
        if over:
            over_count += 1
        total_limit += limit_amount
        total_spent += spent
        items.append(
            dict(
                id=str(row.get("id", "")),
                category=cat,
                month=str(row["month"]),
                color=color_fn(cat),
                limit=limit_amount,
                limit_input=format(limit_amount, ".2f"),
                spent=spent,
                remaining=remaining,
                percent=int(raw_pct),
                bar_percent=min(100, max(0, int(raw_pct))),
                over=over,
                near=near,
                status="over" if over else "near" if near else "ok",
            )
        )
    items.sort(key=lambda item: (-item["percent"], -item["spent"], item["category"]))
    total_pct = (
        int(
            ((total_spent * 100) / total_limit).quantize(
                Decimal(1), rounding=ROUND_HALF_UP
            )
        )
        if total_limit > 0
        else 0
    )
    return dict(
        entries=items,
        total_limit=total_limit,
        total_spent=total_spent,
        total_remaining=total_limit - total_spent,
        total_percent=total_pct,
        total_bar_percent=min(100, max(0, total_pct)),
        total_over=total_spent > total_limit,
        total_near=total_spent <= total_limit and total_pct >= 80,
        over_count=over_count,
    )


def sample_budgets(now):
    """Sample monthly category budgets for the live demo."""
    current = month(now, 0).isoformat()
    previous = month(now, -1).isoformat()
    plan = [
        ("Housing", "12000"),
        ("Food & Dining", "8000"),
        ("Shopping", "3000"),
        ("Transport", "4000"),
        ("Bills", "3000"),
    ]
    rows = []
    for m_iso in (current, previous):
        for i, (cat, limit) in enumerate(plan):
            rows.append(
                dict(
                    id=f"sample-budget-{m_iso[:7]}-{i}",
                    month=m_iso,
                    category=cat,
                    limit_amount=Decimal(limit),
                )
            )
    return rows

