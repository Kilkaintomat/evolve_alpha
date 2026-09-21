#!/usr/bin/env python
"""Две простые фигуры под слайды: критерий отбора и разрыв между окнами.

Многопанельные графики прогонов на проекторе не читаются: на слайд нужен один
сюжет и крупный шрифт. Здесь ровно две картинки, обе из уже посчитанных отчётов.

    PYTHONPATH=src .venv/bin/python scripts/slide_figs.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "slides"
A = ROOT / "experiments" / "fullfit_compare" / "report.json"
B909 = ROOT / "experiments" / "contourB_exp_909" / "report.json"
B910 = ROOT / "experiments" / "contourB_exp_910" / "report.json"

SURFACE, INK, MUTED, GRID = "#fcfcfb", "#1a1a1a", "#6b6b6b", "#e3e3e0"
VAL_COLOR, TEST_COLOR = "#9ec9e2", "#0072B2"

CRITERIA = [
    ("pool448_top32_abs_ic_last2y", "IC за последние 2 года обучения"),
    ("pool448_top32_ic_hit_rate", "доля баров с верным знаком IC"),
    ("pool448_top32", "ICIR за всё обучение"),
    ("pool448_top32_abs_mean_ic", "среднее IC за всё обучение"),
    ("pool448_greedy32", "жадный набор по RankIC"),
]


def _style(ax) -> None:
    ax.set_facecolor(SURFACE)
    ax.grid(True, axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=11)


def criteria_figure(arm: str = "equal_rank") -> None:
    """Один пул, 32 фактора, одна книга — меняется только критерий отбора."""
    report = json.loads(A.read_text())
    rows = []
    for key, label in CRITERIA:
        w = report["sets"][key]["arms"][arm]
        rows.append((label, w["val_2023_2024"]["net_pnl"] * 100,
                     w["test_2025_2026"]["net_pnl"] * 100))
    rows.sort(key=lambda r: r[2])

    fig, ax = plt.subplots(figsize=(14.6, 5.9), facecolor=SURFACE)
    _style(ax)
    y = range(len(rows))
    h = 0.38
    ax.barh([i + h / 2 for i in y], [r[1] for r in rows], height=h, color=VAL_COLOR,
            label="2023–2024, окно отбора")
    ax.barh([i - h / 2 for i in y], [r[2] for r in rows], height=h, color=TEST_COLOR,
            label="2025–2026, отложенная выборка")
    for i, r in enumerate(rows):
        ax.annotate(f"{r[1]:+.0f}%", xy=(r[1], i + h / 2), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=10, color=MUTED)
        ax.annotate(f"{r[2]:+.0f}%", xy=(r[2], i - h / 2), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=10.5,
                    color=TEST_COLOR, fontweight="bold")
    ax.set_yticks(list(y))
    ax.set_yticklabels([r[0] for r in rows], fontsize=12, color=INK)
    ax.set_xlabel("накопленная доходность книги, %", color=MUTED, fontsize=11)
    ax.axvline(0.0, color=GRID, linewidth=1.0)
    ax.margins(x=0.12)
    ax.legend(frameon=False, fontsize=11, loc="lower center",
              bbox_to_anchor=(0.5, 1.0), ncol=2, labelcolor=INK)
    fig.tight_layout()
    path = OUT / "fig_criteria.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")


def gap_figure(metric: str = "net_pnl") -> None:
    """Разрыв VAL минус TEST по подходам, зависящим от прогона, по контурам.

    Для net_pnl состав берётся из свода contour_ab_table.py, а не пересобирается здесь:
    иначе картинка и таблица на соседнем слайде расходятся в числах.

    Накопленная доходность на окнах разной длины (510 и 357 баров) даёт разрыв даже при
    одинаковой годовой ставке, поэтому metric="cagr" считает разрыв годовых: там нулевая
    точка отсчёта действительно ноль. Наборы из пула 448 исключены, они одинаковы во всех
    контурах.
    """
    import pandas as pd

    label_by_tag = {
        "A (exp_22, без вырезов)": "без вырезанных окон\n(exp_22)",
        "B (exp_909, вырезы)": "с вырезами, exp_909",
        "B (exp_910, вырезы)": "с вырезами, exp_910",
    }
    data = []
    if metric == "cagr":
        for label, folder, _ in CONTOURS:
            report = json.loads((ROOT / folder / "report.json").read_text())
            gaps = []
            for name, entry in report["sets"].items():
                if name.startswith("pool448"):
                    continue
                for w in entry["arms"].values():
                    gaps.append((w["val_2023_2024"]["cagr"]
                                 - w["test_2025_2026"]["cagr"]) * 100)
            key = "без вырезанных окон\n(exp_22)" if "exp_22" in label else label
            data.append((key, sum(gaps) / len(gaps), gaps))
        data.reverse()
    else:
        src = ROOT / "experiments" / "exp_909_910" / "contour_ab_net_pnl.csv"
        if not src.is_file():
            raise SystemExit(f"нет {src}: сначала scripts/contour_ab_table.py")
        frame = pd.read_csv(src)
        frame = frame[frame["от_прогона"]]
        for tag, label in label_by_tag.items():
            gaps = frame.loc[frame["контур"] == tag, "разрыв"].tolist()
            data.append((label, sum(gaps) / len(gaps), gaps))
        data.reverse()

    fig, ax = plt.subplots(figsize=(14.6, 5.9), facecolor=SURFACE)
    _style(ax)
    colors = ["#D55E00", "#0072B2", "#56B4E9"]
    for i, (label, mean, gaps) in enumerate(data):
        ax.barh([i], [mean], height=0.30, color=colors[i], alpha=0.85)
        over = [g for g in gaps if g > 0]
        under = [g for g in gaps if g <= 0]
        # Заполненная точка — набор завысил ожидание, полая — на холдауте вышло лучше.
        ax.scatter(over, [i + 0.30] * len(over), s=46, color=colors[i], zorder=3)
        ax.scatter(under, [i + 0.30] * len(under), s=46, facecolor=SURFACE,
                   edgecolor=colors[i], linewidths=1.6, zorder=3)
        ax.annotate(f"{mean:+.1f} п.п.  ·  завысили {len(over)} из {len(gaps)}",
                    xy=(mean, i), xytext=(10 if mean >= 0 else -10, 0),
                    textcoords="offset points", va="center",
                    ha="left" if mean >= 0 else "right", fontsize=12.5,
                    color=INK, fontweight="bold")
    ax.set_yticks(range(len(data)))
    ax.set_yticklabels([d[0] for d in data], fontsize=12.5, color=INK)
    ax.set_xlabel("годовая доходность: VAL 2023–2024 минус TEST 2025–2026, п.п."
                  if metric == "cagr"
                  else "VAL 2023–2024 минус TEST 2025–2026, процентных пунктов",
                  color=MUTED, fontsize=11)
    ax.axvline(0.0, color=MUTED, linewidth=1.6, zorder=2)
    ax.margins(x=0.16)
    if metric == "cagr":
        # Без ориентиров слайд не читается: знак величины сам по себе ничего не говорит.
        ax.annotate("← на холдауте вышло лучше, чем обещал отбор (полые точки)",
                    xy=(-0.4, 2.62), ha="right", fontsize=11, color=MUTED,
                    annotation_clip=False)
        ax.annotate("завышенное ожидание (заполненные) →", xy=(0.4, 2.62),
                    ha="left", fontsize=11, color=MUTED, annotation_clip=False)
    else:
        ax.annotate("точки — отдельные наборы допуска", xy=(0.99, 0.03),
                    xycoords="axes fraction", ha="right", fontsize=10, color=MUTED)
    fig.tight_layout()
    path = OUT / ("fig_gap_cagr.png" if metric == "cagr" else "fig_gap.png")
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")


def holdout_figure() -> None:
    """Итог на отложенной выборке: наборы против рынка и ставки, один столбик на строку."""
    report = json.loads(A.read_text())
    rows = [
        ("среднее 32 кластеров", report["sets"]["clustermean32"]["arms"]["equal_rank"]),
        ("топ-32 по свежему IC", report["sets"]["pool448_top32_abs_ic_last2y"]["arms"]["equal_rank"]),
        ("библиотека strong 263", report["sets"]["strong263"]["arms"]["equal_rank"]),
        ("библиотека base 347", report["sets"]["base347"]["arms"]["equal_rank"]),
        ("пул 448, без отбора", report["sets"]["pool448"]["arms"]["equal_rank"]),
    ]
    data = [(label, w["test_2025_2026"]["net_pnl"] * 100,
             w["test_2025_2026"]["max_drawdown"] * 100) for label, w in rows]
    bench = report["benchmarks"]
    data.append(("RUONIA, денежный рынок",
                 bench["ruonia"]["test_2025_2026"]["net_pnl"] * 100, 0.0))
    data.append(("IMOEX, рынок акций",
                 bench["imoex"]["test_2025_2026"]["net_pnl"] * 100,
                 bench["imoex"]["test_2025_2026"]["max_drawdown"] * 100))
    data.sort(key=lambda r: r[1])

    fig, ax = plt.subplots(figsize=(14.6, 5.9), facecolor=SURFACE)
    _style(ax)
    for i, (label, pnl, mdd) in enumerate(data):
        # Эталоны серым: это опорные уровни, а не ещё две конфигурации книги.
        color = MUTED if "RUONIA" in label or "IMOEX" in label else TEST_COLOR
        ax.barh([i], [pnl], height=0.55, color=color)
        # Подпись всегда справа от нуля: у отрицательного столбика она иначе
        # наезжает на название строки.
        ax.annotate(f"{pnl:+.1f}%   просадка {mdd:.0f}%", xy=(max(pnl, 0.0), i),
                    xytext=(6, 0), textcoords="offset points", va="center",
                    ha="left", fontsize=11.5, color=INK)
    ax.set_yticks(range(len(data)))
    ax.set_yticklabels([d[0] for d in data], fontsize=12.5, color=INK)
    ax.set_xlabel("накопленная доходность за 2025 и 2026 годы, %", color=MUTED, fontsize=11)
    ax.axvline(0.0, color=GRID, linewidth=1.0)
    ax.margins(x=0.22)
    fig.tight_layout()
    path = OUT / "fig_holdout.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")


CURVE_SETS = {
    "clustermean32": ("среднее 32 кластеров", "#CC79A7"),
    "pool448_top32_abs_ic_last2y": ("топ-32 по свежему IC", "#E69F00"),
    "strong263": ("библиотека strong 263", "#0072B2"),
    "base347": ("библиотека base 347", "#009E73"),
    "pool448": ("пул 448, без отбора", "#8C6D31"),
}
BENCH = {"imoex": ("IMOEX", (0, (1, 1))), "ruonia": ("RUONIA", (0, (3, 2, 1, 2)))}


def _series(base: Path, name: str, arm: str, window: str):
    import pandas as pd

    p = base / "series" / f"{name}__{arm}__{window}.csv"
    if not p.is_file():
        return None
    net = pd.read_csv(p, parse_dates=["begin"]).set_index("begin")["net"]
    return (1.0 + net).cumprod()


def curves_figure(window: str, title_tag: str, arm: str = "equal_rank",
                  base: Path | None = None, sets: dict | None = None,
                  stem: str | None = None) -> None:
    """Капитал и просадка крупно: несколько серий, подписи итога у правого края."""
    base = base or (ROOT / "experiments" / "fullfit_compare")
    sets = sets or CURVE_SETS
    fig, (ax, axd) = plt.subplots(2, 1, figsize=(14.6, 5.9), facecolor=SURFACE,
                                  sharex=True, gridspec_kw={"height_ratios": (2, 1)})
    ends = []
    for name, (label, color) in sets.items():
        eq = _series(base, name, arm, window)
        if eq is None:
            continue
        pct = (eq / eq.iloc[0] - 1.0) * 100.0
        ax.plot(pct.index, pct.values, color=color, linewidth=1.7, zorder=3, label=label)
        axd.plot(pct.index, (eq / eq.cummax() - 1.0) * 100.0, color=color,
                 linewidth=1.3, zorder=3)
        ends.append((float(pct.iloc[-1]), pct.index[-1], color))
    for key, (label, style) in BENCH.items():
        eq = _series(base, "benchmark", key, window)
        if eq is None:
            continue
        pct = (eq / eq.iloc[0] - 1.0) * 100.0
        ax.plot(pct.index, pct.values, color=MUTED, linestyle=style, linewidth=1.4,
                zorder=2, label=label)
        axd.plot(pct.index, (eq / eq.cummax() - 1.0) * 100.0, color=MUTED,
                 linestyle=style, linewidth=1.1, zorder=2)
        ends.append((float(pct.iloc[-1]), pct.index[-1], MUTED))
    # Подписи итога разводятся по вертикали: без этого близкие концы наезжают.
    span = max(v for v, _, _ in ends) - min(v for v, _, _ in ends)
    placed = []
    for value, when, color in sorted(ends):
        y = value if not placed else max(value, placed[-1] + max(span * 0.06, 2.5))
        placed.append(y)
        ax.annotate(f"{value:+.0f}%", xy=(when, y), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=12,
                    color=color, annotation_clip=False)
    for a in (ax, axd):
        a.set_facecolor(SURFACE)
        a.grid(True, color=GRID, linewidth=0.8)
        a.set_axisbelow(True)
        for side in ("top", "right"):
            a.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            a.spines[side].set_color(GRID)
        a.tick_params(colors=MUTED, labelsize=11)
        a.axhline(0.0, color=GRID, linewidth=1.0)
    ax.margins(x=0.10)
    ax.set_ylabel("доходность, %", color=MUTED, fontsize=12)
    axd.set_ylabel("просадка, %", color=MUTED, fontsize=12)
    ax.legend(frameon=False, fontsize=11.5, ncol=3, loc="upper left", labelcolor=INK)
    ax.set_title(title_tag, color=INK, fontsize=12.5, loc="left")
    fig.tight_layout()
    path = OUT / (stem or f"fig_curves_{window}.png")
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")


CONTOURS = (
    ("без вырезов, exp_22", "experiments/fullfit_compare", "#D55E00"),
    ("вырезы, exp_909", "experiments/contourB_exp_909", "#0072B2"),
    ("вырезы, exp_910", "experiments/contourB_exp_910", "#56B4E9"),
)


def decay_figure(metric: str = "sharpe") -> None:
    """Что стало с метрикой при переходе с окна 2023-2024 на 2025-2026.

    Сравниваются не уровни, а наклон: у каждого набора две точки, слева окно отбора,
    справа отложенная выборка. Метрика годовая (Sharpe или CAGR), поэтому окна разной
    длины сравнимы напрямую, в отличие от накопленной доходности.

    Наборы из пула 448 исключены: они одинаковы во всех контурах и наклон не различают.
    """
    fig, ax = plt.subplots(figsize=(14.6, 5.9), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    scale = 100.0 if metric == "cagr" else 1.0
    means = []
    for k, (label, folder, color) in enumerate(CONTOURS):
        report = json.loads((ROOT / folder / "report.json").read_text())
        pairs = []
        for name, entry in report["sets"].items():
            if name.startswith("pool448"):
                continue
            for arm, w in entry["arms"].items():
                pairs.append((w["val_2023_2024"][metric] * scale,
                              w["test_2025_2026"][metric] * scale))
        for v, t in pairs:
            ax.plot([0, 1], [v, t], color=color, linewidth=0.9, alpha=0.35, zorder=2)
            ax.scatter([0, 1], [v, t], s=16, color=color, alpha=0.4, zorder=2)
        mv = sum(p[0] for p in pairs) / len(pairs)
        mt = sum(p[1] for p in pairs) / len(pairs)
        means.append((label, color, mv, mt, len(pairs)))
        ax.plot([0, 1], [mv, mt], color=color, linewidth=3.2, zorder=4)
        ax.scatter([0, 1], [mv, mt], s=70, color=color, zorder=5)
        ax.annotate(f"{mv:.2f}", xy=(0, mv), xytext=(-10, 0), textcoords="offset points",
                    va="center", ha="right", fontsize=11.5, color=color)
    # Правые подписи разводятся по вертикали: у контуров A и exp_909 концы почти
    # совпадают, и без этого подписи ложатся друг на друга.
    spread = max(m[3] for m in means) - min(m[3] for m in means)
    placed = []
    for label, color, mv, mt, _ in sorted(means, key=lambda m: m[3]):
        y = mt if not placed else max(mt, placed[-1] + max(spread * 0.35, 0.12))
        placed.append(y)
        ax.annotate(f"{label}: {mt - mv:+.2f}", xy=(1, y), xytext=(14, 0),
                    textcoords="offset points", va="center", fontsize=12.5,
                    color=color, fontweight="bold", annotation_clip=False)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["окно отбора\n2023 и 2024", "отложенная выборка\n2025 и 2026"],
                       fontsize=13, color=INK)
    ax.set_xlim(-0.22, 1.42)
    ax.set_ylabel("Sharpe" if metric == "sharpe" else "годовая доходность, %",
                  color=MUTED, fontsize=12)
    ax.grid(True, axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=11)
    ax.set_title("Тонкие линии — отдельные наборы допуска, толстая — среднее по контуру",
                 color=MUTED, fontsize=11, loc="left")
    fig.tight_layout()
    path = OUT / f"fig_decay_{metric}.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}  " + "; ".join(
        f"{m[0]} {m[2]:.2f}->{m[3]:.2f} (n={m[4]})" for m in means))


def _stage2_sets(report: dict) -> list[tuple[str, int, dict]]:
    """Наборы стадии 2 прогона: base/medium/strong с числом факторов."""
    out = []
    for name, entry in report["sets"].items():
        for role in ("strong", "medium", "base"):
            if name.startswith(role) and name[len(role):].isdigit():
                out.append((role, entry["n_factors"], entry))
    return out


def fixed_k_figure(arm: str = "equal_rank") -> None:
    """Разрыв между окнами, когда размер набора зафиксирован на 32.

    На соседнем слайде разрыв меряется на библиотеках стадии 2, а они в каждом
    контуре своего размера: 347 против 118 против 190. Здесь размер один и тот же,
    меняется только контур — кластеры строятся на библиотеке своего прогона.
    """
    rows = [("clusters32", "представители 32 кластеров"),
            ("clustermean32", "среднее 32 кластеров")]
    fig, ax = plt.subplots(figsize=(14.6, 5.9), facecolor=SURFACE)
    _style(ax)
    h = 0.26
    for j, (label, folder, color) in enumerate(CONTOURS):
        report = json.loads((ROOT / folder / "report.json").read_text())
        gaps = []
        for key, _ in rows:
            w = report["sets"][key]["arms"][arm]
            gaps.append((w["val_2023_2024"]["net_pnl"]
                         - w["test_2025_2026"]["net_pnl"]) * 100)
        for i, gap in enumerate(gaps):
            y = i + (1 - j) * h
            ax.barh([y], [gap], height=h * 0.86, color=color,
                    label=label if i == 0 else None)
            ax.annotate(f"{gap:+.1f}", xy=(gap, y), xytext=(6, 0),
                        textcoords="offset points", va="center", fontsize=11.5,
                        color=color, fontweight="bold")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[1] for r in rows], fontsize=12.5, color=INK)
    ax.set_xlabel("VAL 2023–2024 минус TEST 2025–2026, процентных пунктов",
                  color=MUTED, fontsize=11)
    ax.axvline(0.0, color=GRID, linewidth=1.0)
    ax.margins(x=0.14)
    ax.legend(frameon=False, fontsize=11.5, loc="lower center",
              bbox_to_anchor=(0.5, 1.0), ncol=3, labelcolor=INK)
    fig.tight_layout()
    path = OUT / "fig_fixed_k.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")


def gap_vs_size_figure(arm: str = "equal_rank") -> None:
    """Разрыв между окнами против размера библиотеки, все контуры на одной оси.

    Библиотеки стадии 2 дают шесть точек, кластеры — три точки при K=32. Если разрыв
    определяется вырезами, точки должны разделиться по цвету; если размером — лечь
    вдоль оси X независимо от цвета.
    """
    fig, ax = plt.subplots(figsize=(14.6, 5.9), facecolor=SURFACE)
    _style(ax)
    ax.grid(True, axis="y", color=GRID, linewidth=0.8)
    for label, folder, color in CONTOURS:
        report = json.loads((ROOT / folder / "report.json").read_text())
        for role, n, entry in _stage2_sets(report):
            w = entry["arms"][arm]
            gap = (w["val_2023_2024"]["net_pnl"] - w["test_2025_2026"]["net_pnl"]) * 100
            ax.scatter([n], [gap], s=150, color=color, zorder=4)
            ax.annotate(f"{role} {n}", xy=(n, gap), xytext=(0, 13),
                        textcoords="offset points", ha="center", fontsize=10.5,
                        color=color)
        w = report["sets"]["clusters32"]["arms"][arm]
        gap = (w["val_2023_2024"]["net_pnl"] - w["test_2025_2026"]["net_pnl"]) * 100
        ax.scatter([32], [gap], s=150, color=color, marker="D",
                   facecolor="none", linewidths=2.0, zorder=4)
    ax.scatter([], [], s=130, color=MUTED, label="библиотека стадии 2")
    ax.scatter([], [], s=130, color=MUTED, marker="D", facecolor="none",
               linewidths=2.0, label="кластеры, K=32")
    for label, _, color in CONTOURS:
        ax.plot([], [], color=color, linewidth=6, label=label)
    ax.set_xscale("log")
    ax.set_xticks([27, 32, 47, 118, 190, 263, 347])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.get_xaxis().set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(22, 430)
    ax.margins(y=0.22)
    ax.set_xlabel("факторов в наборе", color=MUTED, fontsize=11)
    ax.set_ylabel("разрыв VAL минус TEST, п.п.", color=MUTED, fontsize=11)
    ax.axhline(0.0, color=GRID, linewidth=1.0)
    ax.legend(frameon=False, fontsize=11, loc="lower center",
              bbox_to_anchor=(0.5, 1.0), ncol=5, labelcolor=INK)
    fig.tight_layout()
    path = OUT / "fig_gap_vs_size.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")


SIZE_AXIS = [
    ("pool448", "весь пул"),
    ("pool448_greedy32", "жадный набор"),
    ("pool448_top32", "топ по ICIR"),
    ("pool448_top32_ic_hit_rate", "топ по доле знака"),
    ("pool448_top32_abs_mean_ic", "топ по среднему IC"),
    ("pool448_top32_abs_ic_last2y", "топ по свежему IC"),
    ("clusters32", "представители кластеров"),
    ("clustermean32", "среднее кластеров"),
    ("strong263", "strong"),
    ("base347", "base"),
]


def size_axis_figure(arm: str = "equal_rank") -> None:
    """Результат на холдауте против размера набора, контур без вырезов.

    Восемь наборов по 32 фактора и два набора в сотни: если бы решал объём, точки
    слева лежали бы ниже точек справа.
    """
    report = json.loads(A.read_text())
    rows = []
    for key, label in SIZE_AXIS:
        entry = report["sets"][key]
        rows.append((label, entry["n_factors"],
                     entry["arms"][arm]["test_2025_2026"]["net_pnl"] * 100))
    rows.sort(key=lambda r: r[2])

    fig, ax = plt.subplots(figsize=(14.6, 6.4), facecolor=SURFACE)
    _style(ax)
    bench = report.get("benchmarks", {})
    for key, text in (("ruonia", "RUONIA"), ("imoex", "IMOEX")):
        value = (bench.get(key, {}).get("test_2025_2026") or {}).get("net_pnl")
        if value is None:
            continue
        ax.axvline(value * 100, color=MUTED, linewidth=1.1, linestyle="--", alpha=0.7)
        ax.annotate(f"{text} {value * 100:+.0f}%", xy=(value * 100, 1.005),
                    xycoords=("data", "axes fraction"), xytext=(0, 4),
                    textcoords="offset points", ha="center", fontsize=10.5,
                    color=MUTED, annotation_clip=False)
    for i, (label, n, pnl) in enumerate(rows):
        color = TEST_COLOR if n <= 32 else "#D55E00"
        ax.plot([0, pnl], [i, i], color=color, linewidth=2.4, zorder=3)
        ax.scatter([pnl], [i], s=150, color=color, zorder=4)
        ax.annotate(f"{pnl:+.0f}%", xy=(pnl, i), xytext=(10 if pnl >= 0 else -10, 0),
                    textcoords="offset points", va="center",
                    ha="left" if pnl >= 0 else "right", fontsize=11.5,
                    color=color, fontweight="bold")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{label} · {n}" for label, n, _ in rows], fontsize=12,
                       color=INK)
    ax.scatter([], [], s=130, color=TEST_COLOR, label="32 фактора")
    ax.scatter([], [], s=130, color="#D55E00", label="263, 347 и 448 факторов")
    ax.legend(frameon=False, fontsize=11.5, loc="lower right", labelcolor=INK)
    ax.set_xlabel("накопленная доходность 2025 и 2026, %", color=MUTED, fontsize=11)
    ax.axvline(0.0, color=GRID, linewidth=1.0)
    ax.margins(x=0.13)
    fig.tight_layout()
    path = OUT / "fig_size_axis.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    criteria_figure()
    gap_figure()
    fixed_k_figure()
    gap_vs_size_figure()
    size_axis_figure()
    holdout_figure()
    curves_figure("test_2025_2026", "Отложенная выборка 2025 и 2026, метод equal_rank")
    curves_figure("val_2023_2024", "Окно отбора 2023 и 2024, метод equal_rank")
    lib909 = {"strong27": ("strong 27", "#0072B2"), "medium53": ("medium 53", "#D55E00"),
              "base118": ("base 118", "#009E73")}
    lib910 = {"strong47": ("strong 47", "#0072B2"), "medium150": ("medium 150", "#D55E00"),
              "base190": ("base 190", "#009E73")}
    for exp, sets in ((909, lib909), (910, lib910)):
        curves_figure("test_2025_2026", f"Вырезанные окна, exp_{exp}: холдаут, ic_blend",
                      arm="ic_blend", base=ROOT / "experiments" / f"contourB_exp_{exp}",
                      sets=sets, stem=f"fig_curves_cutout_{exp}.png")
    decay_figure("sharpe")
    decay_figure("cagr")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
