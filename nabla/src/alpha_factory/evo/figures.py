"""Paper figures from paired checkpoint observations and dated P&L increments."""

from collections import defaultdict
from datetime import date, timedelta
from itertools import accumulate

from .theme import PALETTE


def portfolio(plt, doc, kind):
    path = doc.get("pnl_paths", {}).get(kind, {})
    if not path.get("points"):
        return []
    days, increments = zip(*path["points"])
    days = [date.fromisoformat(d) for d in days]
    values = list(accumulate(increments))
    fig, ax = plt.subplots(figsize=(9, 3.7), layout="constrained")
    labels = set()
    for span in path["spans"]:
        role = span["role"]
        if role not in ("val", "oos"):
            continue
        lo = max(days[0], date.fromisoformat(span["start"]))
        hi = min(days[-1], date.fromisoformat(span["end"]))
        if lo <= hi:
            label, color = (
                ("Валидация", "#edd8a4") if role == "val" else ("Тест", "#b9d7e9")
            )
            ax.axvspan(
                lo,
                hi + timedelta(days=1),
                color=color,
                alpha=0.55,
                lw=0,
                label=None if role in labels else label,
            )
            labels.add(role)
    ax.axhline(0, color="#808885", lw=0.7)
    ax.plot(days, values, color=PALETTE["net"], lw=1.55, label=doc["entity"]["name"] if doc.get("comparison_portfolios") else "Накопленный net P&L")
    for book in doc.get("comparison_portfolios", []):
        peer = book["pnl_paths"].get(kind)
        if peer:
            ax.plot(days, list(accumulate(p[1] for p in peer["points"])), ls="--", label=book["label"])
    if path.get("stress"):
        ax.plot(
            days,
            list(accumulate(path["stress"])),
            color="#aa6538",
            lw=1.15,
            label="Стресс издержек",
        )
    ax.set(xlim=(days[0], days[-1] + timedelta(days=1)), ylabel=path["unit"])
    ax.legend(fontsize=8, ncols=3)
    scope = "Весь горизонт" if kind == "horizon" else "Тест отдельно"
    base = (
        "Сумма net-доходностей баров на единичную базу."
        if path["unit"] != "₽"
        else "Сумма дневного денежного P&L после издержек."
    )
    caption = f"{scope}. {doc['entity']['name']}. {days[0]} — {days[-1]}. {base}"
    return [(kind, fig, caption)]


def drawdowns(plt, doc, kind):
    series = []
    capital = doc.get("protocol", {}).get("capital_rub")
    for key, label in [("horizon", "Весь горизонт"), ("test", "Отдельный тест")]:
        path = doc.get("pnl_paths", {}).get(key, {})
        if not path.get("points"):
            continue
        dates, pnl = zip(*path["points"])
        if path.get("drawdown") is not None:
            depths, unit = path["drawdown"], path["drawdown_unit"]
        else:
            net = list(accumulate(pnl))
            peaks = list(accumulate(net, max, initial=0))[1:]
            depths = [x - p for x, p in zip(net, peaks)]
            unit = path["unit"]
            if (
                unit == "₽"
                and capital
                and doc.get("basis") == "fixed_reference_capital"
            ):
                depths, unit = (
                    [100 * d / capital for d in depths],
                    "% опорного капитала",
                )
        series.append(([date.fromisoformat(d) for d in dates], depths, unit, label))
    if not series:
        for w in doc["windows"]:
            if not w.get("daily") or not w.get("capital_rub"):
                continue
            equity = list(
                accumulate(
                    (r["net_pnl_rub"] for r in w["daily"]), initial=w["capital_rub"]
                )
            )
            peaks = accumulate(equity, max)
            values = [(x / p - 1) * 100 for x, p in zip(equity, peaks)]
            series.append(
                (
                    [date.fromisoformat(r["date"]) for r in w["daily"]],
                    values[1:],
                    "% NAV",
                    w["label"],
                )
            )
    epoch_groups = defaultdict(dict)
    for row in doc.get("epoch_ratios", []):
        name = row["metric"].lower().removeprefix("metric.")
        if name not in (
            "max_drawdown",
            "mdd, %",
            "max_drawdown_cref_pct",
            "drawdown_depth_pct",
        ):
            continue
        scale = 100 if name == "max_drawdown" else 1
        scope = (row["subject"], row["numerator"].upper())
        epoch_groups[scope][row["epoch"]] = tuple(
            -abs(v) * scale if v is not None else None
            for v in (row["inside"], row["outside"])
        )
    extra = []
    if any(
        v is not None
        for group in epoch_groups.values()
        for vals in group.values()
        for v in vals
    ):
        ef, ax = plt.subplots(figsize=(9, 3.1), layout="constrained")
        for (subject, role), points in epoch_groups.items():
            epochs = sorted(points)
            for i, tag in enumerate(("IS", role)):
                ax.plot(
                    epochs,
                    [points[e][i] for e in epochs],
                    marker=".",
                    label=f"{subject} · {tag}",
                )
        ax.set(xlabel="Завершённая эпоха", ylabel="MDD, %")
        ax.legend(fontsize=7, ncols=2)
        ax.xaxis.get_major_locator().set_params(integer=True)
        extra.append(
            (
                "drawdown-epochs",
                ef,
                "Максимальная просадка наблюдаемого портфеля на каждом записанном шаге. Пик сбрасывается в начале каждой выборки.",
            )
        )
    if not series:
        return extra
    fig, axes = plt.subplots(
        len(series),
        1,
        squeeze=False,
        figsize=(9, 2.1 * len(series) + 0.7),
        layout="constrained",
    )
    for ax, (dates, vals, unit, label) in zip(axes.flat, series):
        ax.fill_between(dates, vals, 0, color="#e7cfc2")
        ax.plot(dates, vals, color="#914c37", lw=1.0)
        ax.set(title=label, ylabel=unit.split(",")[0].replace("% NAV от пика", "% NAV"))
        ax.axhline(0, color="#647970", lw=0.6)
    return [
        (
            kind,
            fig,
            f"Просадка от предшествующего пика. {doc['entity']['name']}, {min(x[0][0] for x in series)} — {max(x[0][-1] for x in series)}. Пик отдельного теста начинается с его начального капитала."
            + (
                " Для NAV показан минимум каждого торгового дня по исходным барам."
                if any("минимум" in x[2] for x in series)
                else ""
            ),
        )
    ] + extra


def checkpoints(plt, doc, kind):
    metrics = defaultdict(lambda: defaultdict(dict))
    all_epochs = defaultdict(set)
    for row in doc.get("epoch_ratios", []):
        metric = row["metric"]
        is_fitness = metric.casefold().removeprefix("metric.") in (
            "fitness",
            "search_fitness",
            "фитнес",
            "фитнесс",
        )
        if (kind == "fitness-ratio") != is_fitness:
            continue
        label = (row["subject"], row["numerator"])
        metrics[metric][label][row["epoch"]] = row["ratio"]
        all_epochs[label].add(row["epoch"])
    metrics = [
        (m, groups)
        for m, groups in sorted(metrics.items())
        if any(v is not None for vals in groups.values() for v in vals.values())
    ]
    figures = []
    for offset in range(0, len(metrics), 4):
        batch = metrics[offset : offset + 4]
        cols = min(2, len(batch))
        fig, axes = plt.subplots(
            (len(batch) + cols - 1) // cols,
            cols,
            squeeze=False,
            layout="constrained",
            figsize=(9, 3.2 if len(batch) <= 2 else 5.8),
        )
        for ax, (metric, groups) in zip(axes.flat, batch):
            ax.axhline(1, color="#82928c", ls=":", lw=1)
            for (subject, role), vals in groups.items():
                if not any(v is not None for v in vals.values()):
                    continue
                checkpoint_epochs = {int(r["epoch"]) for r in doc.get("observer", [])}
                epochs = sorted(all_epochs[subject, role] | checkpoint_epochs)
                label = f"{subject} · {role.upper()}/IS"
                ax.plot(epochs, [vals.get(e) for e in epochs], marker=".", label=label)
            ax.set(title=metric, xlabel="Эпоха", ylabel="Отношение, ×")
            ticks = sorted({e for vals in groups.values() for e in vals})
            if len(ticks) <= 10:
                ax.set_xticks(ticks)
            else:
                ax.xaxis.get_major_locator().set_params(integer=True)
            ax.legend(fontsize=7)
        for ax in list(axes.flat)[len(batch) :]:
            ax.set_visible(False)
        caption = (
            "Fitness ансамбля по эпохам."
            if kind == "fitness-ratio"
            and all(
                subject == "Ансамбль наблюдателя"
                for _, groups in batch
                for subject, _ in groups
            )
            else "Fitness по эпохам."
            if kind == "fitness-ratio"
            else "Метрики по эпохам. " + ", ".join(m for m, _ in batch) + "."
        )
        roles = sorted(
            {role.upper() + "/IS" for _, groups in batch for _, role in groups}
        )
        caption += " " + ", ".join(roles) + ". Уровень 1 означает равенство значений."
        filename = kind if offset == 0 else f"{kind}-{offset // 4 + 1}"
        figures.append((filename, fig, caption))
    return figures


def ulcer_martin(plt, doc, kind):
    from .risk import checkpoint_history

    history = checkpoint_history(doc)
    windows = [w for w in doc["windows"] if w["role"] in ("train", "val", "oos")]
    if not any(w.get("drawdown_risk") for w in windows):
        windows = [w for w in doc["windows"] if w.get("drawdown_risk")]
    measures = [
        ("ulcer_index_pct", "Ulcer Index, % NAV"),
        ("martin_ratio", "Martin ratio"),
    ]
    panels = []
    for key, label in measures:
        for scope, data in (
            ("Контрольные точки", history.get(key)),
            (
                "Окна итогового объекта",
                [
                    (w["label"], w["drawdown_risk"][key])
                    for w in windows
                    if w.get("drawdown_risk", {}).get(key) is not None
                ],
            ),
        ):
            if data:
                panels.append((scope, label, data))
    if not panels:
        return []
    cols = min(2, len(panels))
    fig, axes = plt.subplots(
        (len(panels) + cols - 1) // cols,
        cols,
        squeeze=False,
        figsize=(9, 2.5 * ((len(panels) + cols - 1) // cols)),
        layout="constrained",
    )
    for ax, (scope, label, data) in zip(axes.flat, panels):
        if isinstance(data, dict):
            for (subject, role), values in data.items():
                steps = sorted(values)
                ax.plot(
                    steps,
                    [values[e] for e in steps],
                    marker=".",
                    label=f"{subject} · {role}",
                )
            ax.set_xlabel("Эпоха")
            epochs = sorted({e for values in data.values() for e in values})
            if len(epochs) <= 10:
                ax.set_xticks(epochs)
            else:
                ax.xaxis.get_major_locator().set_params(integer=True)
            ax.legend(fontsize=7)
        else:
            names, values = zip(*data)
            bars = ax.bar(names, values, color=PALETTE["net"])
            ax.bar_label(
                bars,
                labels=[f"{v:.3g}".replace(".", ",") for v in values],
                padding=3,
                fontsize=8,
            )
            ax.margins(y=0.16)
        ax.set(title=scope, ylabel=label)
        ax.axhline(0, color="#999999", lw=0.6)
    for ax in list(axes.flat)[len(panels) :]:
        ax.set_visible(False)
    caption = "Ulcer Index измеряет глубину и длительность просадок. Martin ratio показывает годовую доходность сверх бенчмарка на единицу этого риска."
    bases = {w.get("drawdown_risk", {}).get("basis") for w in windows}
    if "bar_nav" in bases:
        caption += " В книге robust используются NAV по барам, база RUONIA и минимальный знаменатель 0,1%."
    if "published" in bases and doc.get("project") == "evolve_alpha" and doc.get("native_rows"):
        caption += " NAV и пик начинаются заново на каждом окне. Расчёт по барам книги, база Martin — RUONIA."
    if "daily_nav" in bases:
        caption += f" Дневной NAV с нового пика в каждом окне. База Martin — {doc.get('benchmark') or 'не указана'}."
    return [(kind, fig, caption)]

def comparison_panels(plt, doc, kind):
    panels = []
    for index, book in enumerate(doc.get("comparison_portfolios", []), 1):
        path = book["pnl_paths"].get("horizon", {})
        if not path.get("points"):
            continue
        days, pnl = zip(*path["points"])
        fig, ax = plt.subplots(figsize=(9, 2.8), layout="constrained")
        ax.plot([date.fromisoformat(d) for d in days], list(accumulate(pnl)), color=PALETTE["net"])
        ax.set(title=book["label"], ylabel=path["unit"])
        ax.axhline(0, color="#888888", linewidth=.6)
        panels.append((f"comparison-{index}", fig, book["label"] + ". Накопленный P&L за весь горизонт."))
    return panels
