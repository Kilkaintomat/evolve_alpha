"""Headless PNGs from normalized observations. Never execute candidate code."""

import math
import shutil
from itertools import accumulate

from . import figures, progress
from .common import within
from .theme import PALETTE

KINDS = (
    'drawdown', 'ulcer-martin', 'candidate-metrics', 'comparisons', 'horizon', 'test', 'fitness-ratio',
    'epoch-ratios', 'native', 'performance', 'evolution', 'diagnostics', 'transfer', 'nav',
)


def daily_plot(plt, doc, windows):
    fig, axes = plt.subplots(
        2,
        len(windows),
        squeeze=False,
        sharey="row",
        figsize=(4 * len(windows) + 1, 5.6),
        gridspec_kw={"height_ratios": [2, 1]},
        layout="constrained",
    )
    for j, w in enumerate(windows):
        rows, capital = w["daily"], w["capital_rub"]
        ax, lower = axes[:, j]
        for key, color, label in [
            ("net_pnl_rub", PALETTE["net"], "Net"),
            (
                "benchmark_pnl_rub",
                PALETTE["benchmark"],
                doc.get("benchmark") or "Бенчмарк",
            ),
        ]:
            vals = [r.get(key) for r in rows]
            if None in vals:
                continue
            curve = [0, *accumulate(100 * x / capital for x in vals)]
            ax.plot(curve, color=color, label=label)
            if key == "net_pnl_rub":
                peaks = list(accumulate(curve, max))
                dd = [value - peak for value, peak in zip(curve, peaks)]
                lower.fill_between(range(len(dd)), dd, 0, color=PALETTE["drawdown"])
        ax.set_title(w["label"])
        ax.legend()
        ticks = sorted({1, len(rows) // 2 or 1, len(rows)})
        lower.set_xticks(
            ticks,
            [rows[i - 1]["date"] for i in ticks],
            rotation=15,
            ha="right",
            fontsize=8,
        )
        ax.tick_params(labelbottom=False)
    axes[0, 0].set_ylabel("P&L, % опорного капитала")
    axes[1, 0].set_ylabel("Просадка, % опорного капитала")
    return fig


def epoch_plot(plt, doc, records):
    fig, (ax, counts) = plt.subplots(
        2, 1, sharex=True, figsize=(8, 5), layout="constrained"
    )
    x = [r["epoch"] for r in records]
    series = doc.get("search_progress", {})
    for key in ("best", "median", "mean", "frontier"):
        if key in series:
            steps, values = zip(*series[key]["points"])
            ax.plot(steps, values, marker=".", label=series[key]["label"])
    if not ax.lines and any(r.get("observer_sharpe") is not None for r in records):
        ax.plot(
            x,
            [r.get("observer_sharpe") for r in records],
            marker=".",
            label="Sharpe наблюдателя",
        )
    if ax.lines:
        ax.legend(fontsize=8)
    else:
        ax.set_visible(False)
    for key in (
        "count",
        "valid",
        "archive",
        "observer_archive",
        "admitted",
        "trials",
        "stored",
    ):
        if key not in series:
            continue
        steps, values = zip(*series[key]["points"])
        if key == "count":
            counts.bar(
                steps,
                values,
                alpha=0.55,
                color=PALETTE["net"],
                label=series[key]["label"],
            )
        else:
            counts.plot(steps, values, marker=".", label=series[key]["label"])
    if counts.has_data():
        counts.legend(fontsize=8)
    partial = [r["epoch"] for r in records if r.get("partial")]
    for number, epoch in enumerate(partial):
        ax.axvline(
            epoch,
            color="#9c6615",
            ls=":",
            label="Неполная эпоха" if number == 0 else None,
        )
    if partial:
        ax.legend()
    counts.set(xlabel="Эпоха", ylabel="Количество")
    ax.set_ylabel("Fitness / Sharpe")
    return fig


def diagnostic_series(doc):
    if doc.get("diagnostics"):
        return doc["diagnostics"]
    from statistics import median

    groups = {}
    for c in doc["selection"].get("candidates", []):
        m = c.get("native_metrics", {})
        if c.get("epoch") is None or not (c.get("valid") or m.get("is_valid") == 1):
            continue
        for k in ("rank_ic", "coverage", "sharpe", "calmar", "mdd", "net_pnl"):
            value = m.get(k)
            if isinstance(value, (int, float)) and math.isfinite(value):
                groups.setdefault(k, {}).setdefault(int(c["epoch"]), []).append(value)
    return {
        key: [[epoch, median(v), min(v), max(v)] for epoch, v in sorted(items.items())]
        for key, items in groups.items()
    }


def make(doc, root, out, kinds):
    windows = [
        w
        for w in doc["windows"]
        if doc.get("basis") == "fixed_reference_capital"
        and w["role"] not in ("val_oos", "train_val", "train_val_oos")
        and w.get("daily")
        and w.get("capital_rub")
    ]
    rows = progress.epochs(doc)
    points = doc["selection"].get("transfer_points", [])
    assets = doc.get("saved_figures", {})
    rendered, missing = [], {}
    included = set()
    if "native" in kinds:
        for n, item in enumerate(doc.get("archive_figures", [])):
            target = out / f"native_{n:03d}.png"
            shutil.copyfile(within(root, item["path"]), target)
            included.add(item["sha256"])
            rendered.append({**item, "kind": "native", "path": target.name})
        if not included:
            missing["native"] = "Штатные PNG отсутствуют."
    for kind in dict.fromkeys(kinds):
        if kind == "native":
            continue
        if kind == "diagnostics" and any(f["kind"] == "candidate-metrics" and not f.get("source_path") for f in rendered):
            continue
        if kind == "candidate-metrics":
            native = next((f for f in doc.get("archive_figures", []) if
                           f.get("source_path") == "plots/metrics_children.png"), None)
            if native:
                target = out / "candidate-metrics.png"
                shutil.copyfile(within(root, native["path"]), target)
                rendered.append({**native, "kind": kind, "path": target.name,
                                 "caption": "Метрики кандидатов · plots/metrics_children.png"})
                continue
        if kind == "test" and not doc.get("pnl_paths", {}).get("test", {}).get(
            "points"
        ):
            original = assets.get("performance", {})
            if "robust/test_curves.csv" in original.get("source_path", ""):
                target = out / "test.png"
                shutil.copyfile(within(root, original["path"]), target)
                rendered.append({**original, "kind": kind, "path": target.name})
                continue
        if kind in (
            "test",
            "horizon",
            "drawdown",
            "ulcer-martin",
            "fitness-ratio",
            "epoch-ratios",
            "comparisons",
        ):
            import matplotlib

            matplotlib.use("Agg")
            from matplotlib import pyplot as plt

            render = {
                "comparisons": figures.comparison_panels,
                "horizon": figures.portfolio,
                "test": figures.portfolio,
                "drawdown": figures.drawdowns,
                "ulcer-martin": figures.ulcer_martin,
                "fitness-ratio": figures.checkpoints,
                "epoch-ratios": figures.checkpoints,
            }[kind]
            panels = render(plt, doc, kind)
            for filename, fig, caption in panels:
                target = out / (filename + ".png")
                try:
                    fig.savefig(target, dpi=145)
                finally:
                    plt.close(fig)
                rendered.append(dict(kind=kind, path=target.name, caption=caption))
            if not panels:
                missing[kind] = {
                    "comparisons": "Нет сопоставимых контрольных портфелей.",
                    "ulcer-martin": "Нет наблюдений Ulcer Index или Martin ratio.",
                    "drawdown": "Нет ряда портфеля для расчёта просадки.",
                    "test": "Нет отдельного тестового ряда.",
                    "horizon": "Нет сквозного ряда P&L.",
                    "fitness-ratio": "Нет парных значений fitness с определённым отношением.",
                    "epoch-ratios": "Нет парных поэпоховых метрик с определённым отношением.",
                }[kind]
            continue
        saved = assets.get("diagnostics" if kind == "candidate-metrics" else kind)
        destination = out / f"{kind}.png"
        if kind in ("candidate-metrics", "diagnostics") and any(diagnostic_series(doc).values()):
            draw = "diagnostics"
        elif kind == "performance" and windows:
            draw = "daily"
        elif kind == "nav" and any(
            w.get("daily") and w.get("alpha_view", {}).get("equity") is not None
            for w in doc["windows"]
        ):
            draw = "nav"
        elif (
            kind == "evolution"
            and rows
            and (
                doc.get("search_progress")
                or any(r.get("observer_sharpe") is not None for r in rows)
            )
        ):
            draw = "epochs"
        elif kind == "transfer" and points:
            draw = "transfer"
        elif saved:
            if saved.get("sha256") in included:
                if kind in ("evolution", "candidate-metrics"):
                    native = next(
                        f for f in rendered if f.get("sha256") == saved["sha256"]
                    )
                    rendered.append(
                        {**native, "kind": kind, "caption": saved["caption"]}
                    )
                continue
            shutil.copyfile(within(root, saved["path"]), destination)
            rendered.append({**saved, "kind": kind, "path": destination.name})
            continue
        else:
            missing[kind] = {
                "performance": "Нет дневного P&L с базой капитала или сохранённого финального рисунка.",
                "evolution": "Нет записанных эпох или штатного графика поиска.",
                "nav": "Нет дневного денежного P&L и положительного начального NAV.",
                "transfer": "Нет пар Sharpe IS/OOS для отобранных программ.",
                "candidate-metrics": "Нет показателей кандидатов по эпохам.",
                "diagnostics": "Нет поэпоховых метрик валидных кандидатов.",
            }[kind]
            continue
        try:
            import matplotlib

            matplotlib.use("Agg")
            from matplotlib import pyplot as plt
        except ImportError as exc:
            raise ValueError(
                "PNG rendering requires matplotlib (see requirements-demo.lock.txt)"
            ) from exc
        if draw == "daily":
            fig = daily_plot(plt, doc, windows)
            caption = "Дневной net P&L и просадка по доступным окнам. Ось X — сохранённые сессии."
        elif draw == "nav":
            selected = [
                w
                for w in doc["windows"]
                if w.get("daily") and w.get("alpha_view", {}).get("equity") is not None
            ]
            turnover = any(
                all(r.get("turnover_rub") is not None for r in w["daily"])
                for w in selected
            )
            fig, axes = plt.subplots(
                3 if turnover else 2,
                1,
                figsize=(10, 7),
                sharex=True,
                layout="constrained",
            )
            from datetime import date

            for w in selected:
                dates = [date.fromisoformat(r["date"]) for r in w["daily"]]
                vals = list(
                    accumulate(
                        (r["net_pnl_rub"] for r in w["daily"]), initial=w["capital_rub"]
                    )
                )
                peaks = list(accumulate(vals, max))
                axes[0].plot(dates, vals[1:], label=w["label"])
                axes[1].plot(
                    dates, [100 * (x / p - 1) for x, p in zip(vals[1:], peaks[1:])]
                )
                if turnover and all(
                    r.get("turnover_rub") is not None for r in w["daily"]
                ):
                    axes[2].plot(dates, [r["turnover_rub"] for r in w["daily"]])
            axes[0].legend()
            axes[0].set_ylabel("NAV, ₽")
            axes[1].set_ylabel("Просадка, % NAV")
            if turnover:
                axes[2].set_ylabel("Оборот, ₽")
            caption = "Alpha View · капитал и просадка от пика NAV. Начало каждого окна принято за исходный капитал."
        elif draw == "epochs":
            fig = epoch_plot(plt, doc, rows)
            caption = (
                "Записи штатного наблюдателя за эволюцией."
                if any(r.get("observer_sharpe") is not None for r in rows)
                else "Fitness и число альф сгруппированы по эпохе создания в сохранённом архиве. Попытки и размер архива наблюдателя относятся к завершённым контрольным точкам."
                if doc["project"] == "evolve_alpha"
                and "trials" in doc.get("search_progress", {})
                else "Fitness и число альф сгруппированы по эпохе создания в сохранённом архиве."
                if doc["project"] == "evolve_alpha"
                else "Ход поиска по сохранённым записям эпох."
            )
        elif draw == "diagnostics":
            series = [(k, v) for k, v in diagnostic_series(doc).items() if v]
            fig, axes = plt.subplots(
                (len(series) + 1) // 2,
                2,
                squeeze=False,
                figsize=(10, 2.6 * ((len(series) + 1) // 2)),
                layout="constrained",
            )
            for ax, (key, values) in zip(axes.flat, series):
                step, med, low, high = zip(*values)
                ax.fill_between(step, low, high, color=PALETTE["band"])
                ax.plot(step, med, color=PALETTE["net"], marker=".")
                ax.set(title=key, xlabel="Эпоха")
            if len(series) % 2:
                axes.flat[-1].set_visible(False)
            caption = "Медиана и диапазон сохранённых валидных кандидатов, в единицах исходной метрики."
        else:
            fig, ax = plt.subplots(figsize=(6, 5), layout="constrained")
            x, y = [p["is"] for p in points], [p["oos"] for p in points]
            limits = [min(x + y), max(x + y)]
            ax.scatter(x, y, color=PALETTE["net"])
            ax.plot(limits, limits, ls="--", color="#888")
            ax.set(xlabel="Sharpe IS", ylabel="Sharpe OOS")
            caption = f"Доступно пар наблюдений: {len(points)} из {len(doc['selection'].get('selected_ids') or [])} отобранных."
        try:
            fig.suptitle(
                str(doc["run_id"])
                + "\n"
                + str(doc["entity"]["name"] if draw == "daily" else caption),
                fontsize=10,
            )
            fig.savefig(destination, dpi=130)
        finally:
            plt.close(fig)
        rendered.append(dict(kind=kind, path=destination.name, caption=caption))
    return rendered, missing
