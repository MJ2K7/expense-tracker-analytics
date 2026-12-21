from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from nicegui import ui
from nicegui.elements.mixins.text_element import TextElement

from finance import CATEGORIES, COLORS, money

ROOT = Path(__file__).resolve().parent
templates = Environment(
    loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape()
)
templates.globals.update(money=money)


def block(classes="", tag="div"):
    return ui.element(tag).classes(classes)


def render(name, **context):
    # Only local autoescaped templates enter this HTML sink.
    html = templates.get_template(name + ".html").render(**context)
    return ui.html(html, sanitize=False).classes("fragment")


def button(label, click, classes="", icon=None):
    control = block(classes, "button").props("type=button").on("click", click)
    with control:
        if icon:
            ui.icon(icon, size="18px")
        TextElement(tag="span", text=label)
    return control


def tabs(labels, current, change):
    def choose(choice):
        for label, control in buttons.items():
            control.props(f"aria-pressed={str(label == choice).lower()}")
        change(choice)

    buttons = {}
    with block("tabs"):
        for label in labels:
            buttons[label] = button(label, lambda _, x=label: choose(x)).props(
                f"aria-pressed={str(label == current).lower()}"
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


def cash_flow(trend, months, motion):
    series = trend[-months:]
    if not any(inc or out for _, _, inc, out in series):
        ui.label(f"No entries in these {months} months.").classes("empty")
        return
    lines = []
    for i, (name, tint) in enumerate(
        [("Income", "#49e2b0"), ("Expenses", "#ff799c")], 2
    ):
        fill = dict(
            type="linear",
            x=0,
            y=0,
            x2=0,
            y2=1,
            colorStops=[
                dict(offset=0, color=tint + "66"),
                dict(offset=1, color=tint + "00"),
            ],
        )
        lines.append(
            dict(
                type="line",
                smooth=0.35,
                name=name,
                showSymbol=False,
                color=tint,
                areaStyle=dict(color=fill),
                lineStyle=dict(width=2.6),
                data=[float(row[i]) for row in series],
            )
        )
    axis = dict(
        axisLine=dict(show=False),
        axisTick=dict(show=False),
        axisLabel=dict(color="#b6b3cc", fontSize=11),
    )
    ui.echart(
        dict(
            animation=motion,
            animationDuration=850,
            grid=dict(left=52, right=18, top=14, bottom=28),
            tooltip=dict(
                trigger="axis",
                renderMode="richText",
                backgroundColor="#211935",
                borderColor="#423959",
                textStyle=dict(color="#fff"),
                **{":valueFormatter": "v => '₹' + v.toLocaleString('en-IN')"},
            ),
            xAxis=dict(
                type="category", boundaryGap=False, data=[r[0] for r in series], **axis
            ),
            yAxis=dict(
                type="value",
                **axis,
                splitLine=dict(lineStyle=dict(color="#ffffff16", type="dashed")),
            ),
            series=lines,
        )
    ).classes("chart")


def insights(data, motion, preview=False):
    stats = [
        ("Total balance", "purple", "account_balance_wallet"),
        ("Total income", "mint", "south_west"),
        ("Total expenses", "rose", "north_east"),
    ]
    cards = [
        (name, tone, icon, data["totals"][i], spark([v[i + 1] for v in data["trend"]]))
        for i, (name, tone, icon) in enumerate(stats)
    ]
    render("stats", cards=cards)
    with block("analytics"):
        with block("chart-panel", "section"):

            def draw(label):
                chart.clear()
                with chart:
                    cash_flow(data["trend"], int(label[:-1]), motion)

            with block("row"):
                TextElement(tag="h2", text="Cash flow")
                tabs(["3M", "6M", "12M"], "6M", draw)
            render("legend")
            chart = block("plot")
            draw("6M")
        with block("chart-panel", "section"):
            with block("row"):
                TextElement(tag="h2", text="Spending breakdown")
                if preview:
                    ui.label("Sample data").classes("demo-label")
            if not data["groups"]:
                ui.label("Add an expense to see your categories.").classes("empty")
                if data["totals"][1]:
                    ui.label("Savings rate 100%").classes("saved")
                return
            with block("distribution"):
                with block("donut"):
                    items = [
                        dict(
                            name=name,
                            value=float(value),
                            itemStyle=dict(color=color(name), borderRadius=5),
                        )
                        for name, value in data["groups"]
                    ]
                    ui.echart(
                        dict(
                            animation=motion,
                            animationDuration=750,
                            tooltip=dict(
                                trigger="item",
                                renderMode="richText",
                                formatter="{b}  ₹{c}",
                            ),
                            series=[
                                dict(
                                    type="pie",
                                    radius=["70%", "96%"],
                                    padAngle=3,
                                    data=items,
                                    label=dict(show=False),
                                )
                            ],
                        )
                    ).classes("ring")
                    rate = data["rate"]
                    with block("donut-center"):
                        TextElement(
                            tag="strong",
                            text="—"
                            if rate is None
                            else "<−999%"
                            if rate < -999
                            else f"{rate}%",
                        )
                        ui.label("Savings rate")
                with block("categories"):
                    for name, value in data["groups"]:
                        with block("row"):
                            with block(tag="span"):
                                ui.element("i").style("background:" + color(name))
                                ui.label(name)
                            TextElement(tag="b", text=money(value))
