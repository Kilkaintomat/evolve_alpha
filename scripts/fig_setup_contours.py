#!/usr/bin/env python
"""Картинки постановки: как устроен контур эволюции и как делятся данные.

Три файла в experiments/setup_figs:

  fig_pipeline_wide      что происходит с кандидатом: сиды, мутации LLM, архив,
                         фитнес, стадия 2, библиотека, композит, книга
  fig_contour_a_wide     полный фит: обучение 2013-2022, стат-тесты и метрики
                         на 2023-2024, тест 2025-2026 закрыт
  fig_contour_b_wide     кросс-валидация: девять вырезанных окон 2014-2022

Окна берутся из паспорта стадии 2 exp_905, а не из списка в коде.

Запуск:
    .venv/bin/python scripts/fig_setup_contours.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "setup_figs"
STAGE2_B = ROOT / "experiments" / "exp_905" / "stage2_report.json"
RATIO = 1700 / 654

TEAL, DEEP, SAND, GREY, RED = "#11C1AC", "#005960", "#E3B778", "#8C939C", "#C1472B"


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        p = OUT / f"{name}.{ext}"
        fig.savefig(p, dpi=170 if ext == "png" else None)
        print(f"wrote {p.relative_to(ROOT)}")
    plt.close(fig)


def windows() -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Девять вырезанных окон из паспорта стадии 2 контура B."""
    p = json.loads(STAGE2_B.read_text())["params"]["fit_exclude"]["windows"]
    return [(pd.Timestamp(a), pd.Timestamp(b)) for a, b in p]


def box(ax, x, y, w, h, text, face, edge, fs=13, tc="#151A26"):
    ax.add_patch(mpatches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012",
        facecolor=face, edgecolor=edge, linewidth=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc, linespacing=1.35)


def arrow(ax, x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.4))


def pipeline() -> None:
    """Контур эволюции: от сидов до метрик книги."""
    fig, ax = plt.subplots(figsize=(17, 17 / RATIO))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    ax.set_xlim(0, 1)
    ax.set_ylim(0.10, 1.02)
    ax.axis("off")

    row1, row2, h, w = 0.60, 0.16, 0.24, 0.155
    xs = [0.02 + i * 0.198 for i in range(5)]
    top = [
        ("Сиды\n204 фактора", "#F4F1EC", GREY),
        ("Мутация LLM\nпереписывает код", "#EAF7F5", TEAL),
        ("Оценка кандидата\nфитнес на обучении", "#EAF7F5", TEAL),
        ("Архив MAP-Elites\nниши поведения", "#EAF7F5", TEAL),
        ("Кандидаты прогона\n687 штук", "#F4F1EC", GREY),
    ]
    for (t, f, e), x in zip(top, xs):
        box(ax, x, row1, w, h, t, f, e)
    for a, b in zip(xs, xs[1:]):
        arrow(ax, a + w + 0.004, row1 + h / 2, b - 0.004, row1 + h / 2)
    # возврат из архива в мутацию: родители берутся из архива
    ax.annotate("", xy=(xs[1] + w / 2, row1 + h + 0.005),
                xytext=(xs[3] + w / 2, row1 + h + 0.005),
                arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.2,
                                connectionstyle="arc3,rad=0.25"))
    ax.text((xs[1] + xs[3]) / 2 + w / 2, row1 + h + 0.10, "родители мутации",
            ha="center", fontsize=12, color=GREY)

    bottom = [
        ("Стадия 2\nстат-тесты допуска", "#FDF3E4", SAND),
        ("Библиотека\nдопущенные факторы", "#FDF3E4", SAND),
        ("Композит\nequal_rank или ic_blend", "#FDF3E4", SAND),
        ("Книга B2\n3 лонг, 3 шорт, 3 бп", "#E8ECEE", DEEP),
        ("Метрики\nPnL, Sharpe, Calmar", "#E8ECEE", DEEP),
    ]
    for (t, f, e), x in zip(bottom, xs):
        box(ax, x, row2, w, h, t, f, e)
    for a, b in zip(xs, xs[1:]):
        arrow(ax, a + w + 0.004, row2 + h / 2, b - 0.004, row2 + h / 2)
    arrow(ax, xs[4] + w / 2, row1 - 0.004, xs[0] + w / 2, row2 + h + 0.004)

    ax.text(0.02, 0.97, "Эволюция", fontsize=15, color=DEEP, va="top")
    ax.text(0.02, 0.50, "Отбор и портфель", fontsize=15, color=DEEP, va="top")
    save(fig, "fig_pipeline_wide")


def stage_band(ax, lo, hi, y, h, color, label, alpha=1.0, hatch=None):
    ax.add_patch(mpatches.Rectangle((mdates.date2num(lo), y),
                                    mdates.date2num(hi) - mdates.date2num(lo), h,
                                    facecolor=color, alpha=alpha, edgecolor="none",
                                    hatch=hatch))
    if label:
        ax.text(mdates.date2num(lo) + (mdates.date2num(hi) - mdates.date2num(lo)) / 2,
                y + h / 2, label, ha="center", va="center", fontsize=14,
                color="#151A26")


def timeline(name: str, rows: list[tuple[str, list]]) -> None:
    """Общая рисовалка контура: строки стадий на одной оси времени.

    Подписи строк стоят слева от оси в её же координатах, поэтому ось времени
    начинается ровно с 2013 года и лишних годовых делений не появляется.
    """
    fig, ax = plt.subplots(figsize=(17, 17 / RATIO))
    fig.subplots_adjust(left=0.19, right=0.99, top=0.97, bottom=0.12)
    lo, hi = pd.Timestamp("2013-01-01"), pd.Timestamp("2026-12-31")
    h = 0.62
    for i, (title, bands) in enumerate(rows):
        y = len(rows) - i - 1
        ax.text(-0.012, y + h / 2, title, ha="right", va="center", fontsize=15,
                color="#151A26", transform=ax.get_yaxis_transform())
        for b in bands:
            stage_band(ax, b["lo"], b["hi"], y, h, b["color"], b.get("label", ""),
                       b.get("alpha", 1.0), b.get("hatch"))
    for year in range(2014, 2027):
        ax.axvline(pd.Timestamp(f"{year}-01-01"), color="#FFFFFF", lw=0.8, zorder=3)
    ax.set_xlim(lo, hi)
    ax.set_ylim(-0.2, len(rows))
    ax.set_yticks([])
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="x", labelsize=13)
    save(fig, name)


def contour_a() -> None:
    t = lambda s: pd.Timestamp(s)
    rows = [
        ("эволюция и обучение комбайнера",
         [{"lo": t("2013-01-08"), "hi": t("2022-12-31"), "color": TEAL,
           "label": "2013-2022, все бары"}]),
        ("стат-тесты стадии 2",
         [{"lo": t("2023-01-01"), "hi": t("2024-12-31"), "color": SAND,
           "label": "2023-2024"}]),
        ("метрики книги",
         [{"lo": t("2023-01-01"), "hi": t("2024-12-31"), "color": SAND,
           "label": "2023-2024, то же окно"}]),
        ("финальный тест",
         [{"lo": t("2025-01-01"), "hi": t("2026-12-31"), "color": "#E8ECEE",
           "label": "2025-2026, закрыт", "hatch": "//"}]),
    ]
    timeline("fig_contour_a_wide", rows)


def contour_b() -> None:
    t = lambda s: pd.Timestamp(s)
    wins = windows()
    holes = [{"lo": a, "hi": b, "color": RED} for a, b in wins]
    rows = [
        ("выбор окон",
         [{"lo": t("2014-01-01"), "hi": t("2022-12-31"), "color": "#F4F1EC",
           "label": "по одному окну в 10 недель на год, 2013 не берётся"}] + holes),
        ("эволюция",
         [{"lo": t("2013-01-08"), "hi": t("2022-12-31"), "color": TEAL,
           "label": "2013-2022 без вырезанных окон"}] +
         [{"lo": a, "hi": b, "color": "#FFFFFF"} for a, b in wins]),
        ("стат-тесты стадии 2",
         [{"lo": t("2014-01-01"), "hi": t("2022-12-31"), "color": "#F4F1EC",
           "label": "только на девяти окнах, 424 бара"}] + holes),
        ("обучение комбайнера",
         [{"lo": t("2013-01-08"), "hi": t("2022-12-31"), "color": TEAL,
           "label": "2013-2022 целиком"}]),
        ("метрики книги",
         [{"lo": t("2023-01-01"), "hi": t("2024-12-31"), "color": SAND,
           "label": "2023-2024"}]),
        ("финальный тест",
         [{"lo": t("2025-01-01"), "hi": t("2026-12-31"), "color": "#E8ECEE",
           "label": "2025-2026, закрыт", "hatch": "//"}]),
    ]
    timeline("fig_contour_b_wide", rows)


def main() -> int:
    pipeline()
    contour_a()
    contour_b()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
