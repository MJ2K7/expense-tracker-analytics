from finance import CATEGORIES, COLORS, money

ICONS = dict(
    zip(
        CATEGORIES,
        "restaurant directions_bus shopping_bag home receipt local_hospital school movie wallet".split(),
    )
)


def color(name):
    return COLORS[CATEGORIES.index(name)] if name in CATEGORIES else COLORS[-1]


def spark(values):
    low = min(values)
    scale = max(values) - low
    points = [42 - float((v - low) / scale) * 36 if scale else 24 for v in values]
    path = f"M0 {points[0]}"
    for i, y in enumerate(points[1:], 1):
        x = i * 10
        path += f" C{x - 6} {points[i - 1]} {x - 4} {y} {x} {y}"
    return path


def stat_cards(data):
    stats = [
        ("Total balance", "purple", "account_balance_wallet"),
        ("Total income", "mint", "south_west"),
        ("Total expenses", "rose", "north_east"),
    ]
    cards = [
        (name, tone, icon, data["totals"][i], spark([v[i + 1] for v in data["trend"]]))
        for i, (name, tone, icon) in enumerate(stats)
    ]
    return cards


def plot(rows):
    """SVG coordinates and accessible tooltip text for the selected months."""
    high = float(max(max(r[2:]) for r in rows))
    lines = []
    if high:
        for col, tint in [(2, "#49e2b0"), (3, "#ff799c")]:
            points = [
                (
                    58 + i * 432 / (len(rows) - 1),
                    156 - 142 * float(r[col]) / high,
                    r[0] + " " + money(r[col]),
                )
                for i, r in enumerate(rows)
            ]
            path = f"M58 {points[0][1]}"
            for (x0, y0, _), (x, y, _) in zip(points, points[1:]):
                mid = (x0 + x) / 2
                path += f" C{mid} {y0} {mid} {y} {x} {y}"
            lines.append((tint, path, points))
    return dict(
        n=len(rows),
        lines=lines,
        ticks=[(156 - i * 35.5, format(high * i / 4, ",.0f")) for i in range(5)],
        months=[(58 + i * 432 / (len(rows) - 1), r[0]) for i, r in enumerate(rows)],
    )
