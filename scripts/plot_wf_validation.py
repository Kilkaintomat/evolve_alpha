"""Кривые PnL и просадки для walk-forward на вырезанных окнах.

То же оформление, что у scripts/plot_stage3_validation.py (цвет — библиотека допуска,
стиль линии — комбайнер, эталоны серым вне палитры), но ряд другой: не сплошная
валидация 2023-2024, а склейка девяти вырезанных окон, на которых комбайнер
переобучался перед каждым окном и ни один фит не видел своё окно.

Ось — порядковый бар склейки, а не календарь. Между дырами лежат месяцы, которых в
ряду нет; на календарной оси девять коротких кусков превратились бы в штрихи, а
перемычки между ними читались бы как торговля. Вертикали — границы дыр, подписи —
год начала дыры.

Эталоны IMOEX и RUONIA берут ровно те же бары и складываются той же склейкой,
иначе сравнивались бы разные куски истории.

    PYTHONPATH=src .venv/bin/python scripts/plot_wf_validation.py
    PYTHONPATH=src .venv/bin/python scripts/plot_wf_validation.py --scheme continuous_strong
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from plot_stage3_validation import (ANNUAL_BARS, ARM_STYLE, BENCH_COLOR, BENCH_STYLE,
                                    GRID, INK, LIB_COLOR, LIB_LABEL, MUTED, SURFACE,
                                    window_metrics)

EXPS = (909, 910)
LIBS = ("strong", "ensemble", "ensemble_nobh")
ARMS = ("equal_rank", "ic_blend")


def hole_windows(exp: int) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    meta = json.loads((EXPERIMENTS / f"exp_{exp}" / "run_meta.json").read_text())
    return [(pd.Timestamp(a), pd.Timestamp(b))
            for a, b in meta["fit_exclude"]["windows"]]


def glue(series: pd.Series, windows) -> pd.Series:
    """Оставить только бары дыр, сохранив календарный порядок."""
    parts = [series.loc[lo:hi] for lo, hi in windows]
    return pd.concat([p for p in parts if len(p)]).sort_index()


def benchmarks(exp: int, index: pd.DatetimeIndex) -> pd.DataFrame:
    """IMOEX и RUONIA на тех же барах, накопление с 1.0 от первого бара склейки."""
    from foundation.market_series import market_return, ruonia_daily_rate
    from foundation.panel_loader import load_panel

    panel = load_panel("train_val", include_warmup=True)
    imoex = market_return(panel).sort_index().reindex(index).fillna(0.0)
    ruonia = ruonia_daily_rate(panel).sort_index().reindex(index).fillna(0.0)
    return pd.DataFrame({"IMOEX": (1.0 + imoex).cumprod(),
                         "RUONIA": (1.0 + ruonia).cumprod()}, index=index)


def load(exp: int, scheme_dir: str | None) -> tuple[dict, pd.DatetimeIndex, list[int]]:
    """Кривые по каждой паре (библиотека, комбайнер) плюс границы дыр в барах."""
    out: dict[tuple[str, str], dict] = {}
    index: pd.DatetimeIndex | None = None
    for lib in LIBS:
        sub = scheme_dir or f"holes_{lib}"
        d = EXPERIMENTS / f"exp_{exp}" / "cutout_wf" / sub
        for arm in ARMS:
            path = d / f"glued_{arm}.csv"
            if not path.is_file():
                continue
            frame = pd.read_csv(path, parse_dates=["begin"]).set_index("begin")
            net = frame["net"].astype(float).fillna(0.0)
            equity = (1.0 + net).cumprod()
            out[(lib, arm)] = {
                "equity": equity / equity.iloc[0],
                "window": window_metrics(pd.DataFrame({"ret": net})),
            }
            if index is None or len(frame.index) > len(index):
                index = frame.index
        if scheme_dir:                       # одна схема на все библиотеки не тайлится
            break
    if index is None:
        raise SystemExit(f"exp_{exp}: не нашёл ни одного glued_*.csv")

    bounds: list[int] = []
    for lo, hi in hole_windows(exp):
        n = int(((index >= lo) & (index <= hi)).sum())
        if n:
            bounds.append((bounds[-1] if bounds else 0) + n)
    return out, index, bounds


def plot(exp: int, data: dict, index: pd.DatetimeIndex, bounds: list[int],
         bench: pd.DataFrame, dst: Path, title: str) -> None:
    fig, (ax_p, ax_d) = plt.subplots(2, 1, figsize=(11, 8), facecolor=SURFACE,
                                     sharex=True,
                                     gridspec_kw={"height_ratios": [2, 1], "hspace": 0.12})
    for ax in (ax_p, ax_d):
        ax.set_facecolor(SURFACE)
        ax.grid(True, color=GRID, linewidth=0.8, alpha=0.9)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
        ax.tick_params(colors=MUTED, labelsize=9)
        for b in bounds[:-1]:
            ax.axvline(b, color=GRID, linewidth=1.0, zorder=0)

    x = np.arange(len(index))
    for name in bench.columns:
        s = (bench[name] / bench[name].iloc[0]).to_numpy()
        ax_p.plot(x, (s - 1.0) * 100.0, color=BENCH_COLOR, linestyle=BENCH_STYLE[name],
                  linewidth=1.6, label=name, zorder=1)
        ax_d.plot(x, (s / np.maximum.accumulate(s) - 1.0) * 100.0, color=BENCH_COLOR,
                  linestyle=BENCH_STYLE[name], linewidth=1.6, zorder=1)

    ends = []
    for (lib, arm), row in data.items():
        eq = row["equity"].to_numpy()
        xs = np.arange(len(eq))
        style = dict(color=LIB_COLOR[lib], linestyle=ARM_STYLE[arm], linewidth=2.0)
        ax_p.plot(xs, (eq - 1.0) * 100.0, label=f"{LIB_LABEL[lib]} · {arm}", **style)
        ax_d.plot(xs, (eq / np.maximum.accumulate(eq) - 1.0) * 100.0, **style)
        ends.append((float(eq[-1] - 1.0) * 100.0, len(eq) - 1))

    span = max(v for v, _ in ends) - min(v for v, _ in ends)
    gap = max(span * 0.05, 0.4)
    placed: list[float] = []
    for value, when in sorted(ends):
        y = value if not placed else max(value, placed[-1] + gap)
        placed.append(y)
        ax_p.annotate(f"{value:+.1f}%", xy=(when, y), xytext=(8, 0),
                      textcoords="offset points", va="center", fontsize=9,
                      color=MUTED, annotation_clip=False)

    ax_p.axhline(0.0, color="#b3b3b0", linewidth=1.2, zorder=0)
    ax_p.set_title(title, color=INK, fontsize=13, pad=14, loc="left")
    ax_p.set_ylabel("накопленный PnL, %", color=MUTED, fontsize=10)
    ax_p.legend(frameon=False, fontsize=9, labelcolor=INK, ncol=2, loc="upper left")
    ax_p.margins(x=0.06)
    ax_d.set_ylabel("просадка от пика, %", color=MUTED, fontsize=10)
    ax_d.axhline(0.0, color="#b3b3b0", linewidth=1.2, zorder=0)

    # Подписи оси — год дыры по центру её отрезка, а не номер бара.
    starts = [0] + bounds[:-1]
    centers = [(a + b) / 2 for a, b in zip(starts, bounds)]
    years = [str(index[min(a, len(index) - 1)].year) for a in starts]
    ax_d.set_xticks(centers)
    ax_d.set_xticklabels(years)
    ax_d.set_xlabel("вырезанные окна подряд (вертикали — границы окон)",
                    color=MUTED, fontsize=10)

    fig.tight_layout()
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def table(exp: int, data: dict) -> pd.DataFrame:
    rows = []
    for (lib, arm), row in data.items():
        w = row["window"]
        rows.append({"эксперимент": exp, "библиотека": LIB_LABEL[lib], "комбайнер": arm,
                     "баров": len(row["equity"]),
                     "доходность": w["total_return"], "годовых": w["cagr"],
                     "sharpe": w["sharpe"], "sortino": w["sortino"],
                     "calmar": w["calmar"], "max_drawdown": w["max_drawdown"]})
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scheme", default=None,
                    help="один каталог вместо holes_<lib>, например continuous_strong")
    args = ap.parse_args()

    frames = []
    for exp in EXPS:
        data, index, bounds = load(exp, args.scheme)
        bench = benchmarks(exp, index)
        plots = EXPERIMENTS / f"exp_{exp}" / "plots"
        plots.mkdir(parents=True, exist_ok=True)
        tag = args.scheme or "wf_holes"
        title = (f"exp_{exp}: PnL и просадка на walk-forward, "
                 f"{len(bounds)} вырезанных окон\n"
                 f"комбайнер переобучается перед каждым окном; книга B2 10/1, 3 бп")
        dst = plots / f"pnl_drawdown_{tag}.png"
        plot(exp, data, index, bounds, bench, dst, title)
        df = table(exp, data)
        df.to_csv(EXPERIMENTS / f"exp_{exp}" / f"metrics_{tag}.csv", index=False)
        frames.append(df)
        b = bench.iloc[-1] / bench.iloc[0] - 1.0
        print(f"exp_{exp}: {len(data)} кривых, {len(index)} баров, {len(bounds)} окон; "
              f"эталоны IMOEX {b['IMOEX']:+.1%}, RUONIA {b['RUONIA']:+.1%} -> "
              f"{dst.relative_to(ROOT)}")

    out = EXPERIMENTS / f"wf_{args.scheme or 'holes'}_summary.md"
    lines = ["# Walk-forward на вырезанных окнах", "",
             "Комбайнер переобучается перед каждым вырезанным окном на видимых барах",
             "слева от него; ни один фит не видел бары своего окна. Книга B2",
             "top_k=10 / n_drop=1, комиссия 3 бп за сторону — тот же контур, что в",
             "таблице валидации 2023-2024.", "",
             "Метрики считаются по СКЛЕЙКЕ окон: календарного времени между ними нет,",
             "годовая ставка берётся по числу торговых баров.", ""]
    lines.append(pd.concat(frames, ignore_index=True).round(3).to_markdown(index=False))
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
