#!/usr/bin/env python
"""Сводный отчёт эксперимента с переворотом знака сигналов ts-альфы.

Сравнивает прогоны с исходным знаком сигнала с их копиями *_flip
(scripts/run_ts_flip.sh, флаг --flip в run_ts_alpha.py) и исходный бенч моделей
с experiments/ts_alpha_bench_flip. Содержимое отчёта:

- суммарные метрики двух комбайнеров по акциям, было/стало:
  портфель mddew (рукава режима B, бета-фильтр, отбор по MDD) и
  равновзвешенная книга режима A (средний дневной pnl_a всех акций);
- медианы по акциям пер-акционной ветки (variant=per_stock), режимы A и B;
- бенч 8 моделей x 5 окон (медианные Sharpe и net_pnl) и его статслой (DSR);
- фигуры: эквити обоих комбайнеров по срезам full/val/test (старт среза = 1),
  хитмэп модель x окно на единой цветовой шкале;
- sanity-чек тождества режима A: pnl_flip = -pnl - 2*fee*|dpos|.

Запуск: ALPHA_PARTITION=test PYTHONPATH=src \
    .venv/bin/python scripts/ts_flip_summary.py
Выход: experiments/ts_flip_summary/{summary.md, *.csv, figs/*.pdf}
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "ts_flip_summary"
FIGS = OUT / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

RUNS = ["ts_alpha_v1", "ts_alpha_v2_all448", "ts_alpha_v3_tsic"] + \
       [f"ts_alpha_exp{e}" for e in range(21, 28)]
BENCH = ROOT / "experiments" / "ts_alpha_bench"
BENCH_FLIP = ROOT / "experiments" / "ts_alpha_bench_flip"
MODELS = ["lgbm", "xgb", "catboost", "rf", "logreg", "lstm", "gru", "alstm"]
WINDOWS = ["w252", "w504", "w756", "w1008", "expanding"]
SLICES = ("full", "val", "test")
FEE = 3e-4

ORIG = "исходный знак"
FLIP = "перевёрнутый знак"
ORIG_LBL = "сигнал как есть"
FLIP_LBL = "знак перевёрнут"
RUN_RU = {
    "ts_alpha_v1": "v1: топ-100 признаков по RankICIR",
    "ts_alpha_v2_all448": "v2: все признаки пула alpha_448",
    "ts_alpha_v3_tsic": "v3: топ признаков по ts-IC",
    **{f"ts_alpha_exp{e}": f"exp_{e}: признаки эволюции" for e in range(21, 28)},
}
SLICE_RU = {"full": "весь период (fit+val+test, от первого сигнала)",
            "val": "VAL 2023–2024", "test": "TEST 2025–2026"}
SLICE_NAME = {"full": "весь период", "val": "VAL 2023–2024",
              "test": "TEST 2025–2026"}

INK = "#20242B"
MUT = "#6A7280"
C_ORIG = "#2F6DA3"
C_FLIP = "#7A1F12"
BENCH_CSV = ROOT / "experiments" / "holdout26_b1" / "sweep_fit" / "benchmarks_full.csv"
BENCH_STYLE = {"mcftrr_ret": ("MCFTRR", "#444444", "--"),
               "imoex_ret": ("IMOEX ценовой", "#6A7280", "-."),
               "ruonia_ret": ("RUONIA", "#8A8983", ":")}
_BENCH_DF = None
FLIP_NOTE = ("флип: дневной сигнал \u22121/0/+1 умножается на \u22121, "
             "лонг и шорт меняются местами, нейтральная зона та же; "
             "синим сигнал как есть, красным перевёрнутый")
plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "text.color": INK, "axes.labelcolor": INK,
})

lines: list[str] = []


def _pair_dirs(run: str) -> tuple[Path, Path] | None:
    a = ROOT / "experiments" / run
    b = ROOT / "experiments" / f"{run}_flip"
    if a.is_dir() and b.is_dir():
        return a, b
    return None


def _mean_pnl_pair(run: str) -> dict[str, pd.Series]:
    """Равновзвешенный средний pnl_a по ОБЩЕМУ множеству акций пары прогонов."""
    pair = _pair_dirs(run)
    if pair is None:
        return {}
    out = {}
    stems = None
    frames = {}
    for tag, base in ((ORIG, pair[0]), (FLIP, pair[1])):
        cols = {f.stem: pd.read_parquet(f)["pnl_a"]
                for f in sorted((base / "backtest").glob("stream_*.parquet"))}
        frames[tag] = cols
        stems = set(cols) if stems is None else stems & set(cols)
    if not stems:
        return {}
    for tag, cols in frames.items():
        df = pd.DataFrame({k: cols[k] for k in sorted(stems)}).fillna(0.0)
        s = df.mean(axis=1)
        out[tag] = s[s.ne(0).cummax()]
    return out


def intro() -> None:
    lines.append("# Переворот знака сигналов ts-альфы: сводный отчёт\n")
    lines.append(
        "Вопрос эксперимента: станет ли PnL комбайнеров положительным, если "
        "перевернуть знак сигналов на бэктесте. Ответ: **нет. Переворот "
        "выигрывает только на срезе VAL 2023–2024 (там исходный сигнал "
        "анти-предсказывал), на TEST 2025–2026 устойчивого плюса не даёт, а на "
        "полном периоде строго хуже исходного знака у всех десяти фиче-сетов: "
        "PnL не зеркалится, издержки платятся в обе стороны.**\n")
    lines.append(
        "Как сделан переворот: знак меняется в точке чтения готовых сигналов "
        "(`s = -s`), переобучения нет, файлы сигналов не тронуты. Порог "
        "нейтральной зоны инвариантен к знаку (квантиль |m|), поэтому число "
        "ненулевых сигналов совпадает точно. Режим A пересчитан тривиально; "
        "режим B (брекеты PT/SL/MHP) пересимулирован честно, его параметры "
        "поквартально перебираются уже на перевёрнутых сигналах; портфель "
        "mddew заново выбирает рукава. Срезы: full = от первого сигнала "
        "прогона, VAL 2023–2024, TEST 2025–2026. Комиссия 3 б.п. на сделку "
        "внутри всех потоков.\n")


def portfolio_table() -> None:
    rows = []
    for run in RUNS:
        pair = _pair_dirs(run)
        if pair is None:
            continue
        for tag, base in ((ORIG, pair[0]), (FLIP, pair[1])):
            f = base / "portfolio" / "portfolio_metrics.json"
            if not f.exists():
                continue
            cards = json.loads(f.read_text())
            for which in SLICES:
                c = (cards.get("mddew") or {}).get(which, {}).get("combined", {})
                rows.append({"run": run, "вариант": tag, "срез": which,
                             "net_pnl": c.get("net_pnl"), "sharpe": c.get("sharpe"),
                             "mdd": c.get("max_drawdown")})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "portfolio_flip.csv", index=False)
    lines.append("## Портфель mddew: суммарные метрики книги\n")
    lines.append("Штатный комбайнер контура: рукава режима B по акциям, "
                 "бета-фильтр, ранжирование по MDD, объединение в одну книгу. "
                 "Метрики считаются на объединённом дневном потоке книги.\n")
    for which in SLICES:
        sub = df[df["срез"] == which].pivot(index="run", columns="вариант",
                                            values=["net_pnl", "sharpe"])
        if sub.empty:
            continue
        lines.append(f"### {SLICE_NAME[which]}\n")
        lines.append("| прогон | PnL, исходный | PnL, перевёрнутый "
                     "| Sharpe, исходный | Sharpe, перевёрнутый |")
        lines.append("|---|---|---|---|---|")
        for run in sub.index:
            try:
                lines.append(
                    f"| {run} | {sub[('net_pnl', ORIG)][run]:+.1%} "
                    f"| {sub[('net_pnl', FLIP)][run]:+.1%} "
                    f"| {sub[('sharpe', ORIG)][run]:+.2f} "
                    f"| {sub[('sharpe', FLIP)][run]:+.2f} |")
            except (KeyError, TypeError, ValueError):
                continue
        lines.append("")


def stock_book_table() -> None:
    """Суммарные метрики равновзвешенной книги режима A (второй комбайнер:
    средний дневной pnl_a общего множества акций пары прогонов)."""
    from ts_alpha.metrics import stream_metrics, slice_mask
    rows = []
    for run in RUNS:
        for tag, s in _mean_pnl_pair(run).items():
            for which in SLICES:
                card = stream_metrics(s[slice_mask(s.index, which).values])
                rows.append({"run": run, "вариант": tag, "срез": which} | card)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "stock_book_flip.csv", index=False)
    lines.append("## Равновзвешенный портфель режима A: суммарные метрики\n")
    lines.append("Портфель из сигналов всех 69 акций с равными весами, без "
                 "отбора и фильтров (в отличие от mddew, который отбирает "
                 "акции и торгует режимом B). Плюс полного периода делают "
                 "немногие сильные акции: медианы по акциям отрицательные, "
                 "см. следующую секцию.\n")
    for which in SLICES:
        lines.append(f"### {SLICE_NAME[which]}\n")
        lines.append("| прогон | PnL, исх. | PnL, перев. | Sharpe, исх. "
                     "| Sharpe, перев. | MDD, исх. | MDD, перев. "
                     "| Sortino, исх. | Sortino, перев. |")
        lines.append("|---|---|---|---|---|---|---|---|---|")
        for run in RUNS:
            c = {}
            for tag in (ORIG, FLIP):
                sub = df[(df["run"] == run) & (df["вариант"] == tag)
                         & (df["срез"] == which)]
                c[tag] = sub.iloc[0] if len(sub) else None
            if c[ORIG] is None or c[FLIP] is None:
                continue
            o, fl = c[ORIG], c[FLIP]
            lines.append(
                f"| {run} | {o['net_pnl']:+.1%} | {fl['net_pnl']:+.1%} "
                f"| {o['sharpe']:+.2f} | {fl['sharpe']:+.2f} "
                f"| {o['max_drawdown']:.1%} | {fl['max_drawdown']:.1%} "
                f"| {o['sortino']:+.2f} | {fl['sortino']:+.2f} |")
        lines.append("")


def stock_table() -> None:
    """Медианы по акциям пер-акционной ветки (variant=per_stock)."""
    rows = []
    for run in RUNS:
        pair = _pair_dirs(run)
        if pair is None:
            continue
        for tag, base in ((ORIG, pair[0]), (FLIP, pair[1])):
            f = base / "backtest" / "per_stock_metrics.csv"
            if not f.exists():
                continue
            df = pd.read_csv(f)
            df = df[df["variant"] == "per_stock"]
            for (mode, which), grp in df.groupby(["mode", "slice"]):
                rows.append({"run": run, "вариант": tag, "mode": mode,
                             "срез": which,
                             "net_pnl_med": float(grp["net_pnl"].median()),
                             "sharpe_med": float(grp["sharpe_raw"].median()),
                             "n": int(len(grp))})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "per_stock_flip.csv", index=False)
    lines.append("## Пер-акционная ветка: медианы по акциям\n")
    lines.append("Своя модель и свой Optuna на акцию (variant=per_stock). "
                 "Медианные net_pnl и Sharpe по 69 акциям.\n")
    for mode in ("A", "B"):
        lines.append(f"### режим {mode}\n")
        lines.append("| прогон | срез | PnL, исх. | PnL, перев. "
                     "| Sharpe, исх. | Sharpe, перев. |")
        lines.append("|---|---|---|---|---|---|")
        for run in RUNS:
            for which in SLICES:
                cells = {}
                for tag in (ORIG, FLIP):
                    sub = df[(df["run"] == run) & (df["вариант"] == tag)
                             & (df["mode"] == mode) & (df["срез"] == which)]
                    cells[tag] = ((float(sub["net_pnl_med"].iloc[0]),
                                   float(sub["sharpe_med"].iloc[0]))
                                  if len(sub) else (np.nan, np.nan))
                if all(v != v for v in cells[ORIG] + cells[FLIP]):
                    continue
                lines.append(f"| {run} | {SLICE_NAME[which]} "
                             f"| {cells[ORIG][0]:+.3f} | {cells[FLIP][0]:+.3f} "
                             f"| {cells[ORIG][1]:+.2f} | {cells[FLIP][1]:+.2f} |")
        lines.append("")


def bench_table() -> tuple[pd.DataFrame | None, pd.DataFrame | None]:
    out = {}
    for tag, base in ((ORIG, BENCH), (FLIP, BENCH_FLIP)):
        f = base / "bench_metrics.csv"
        out[tag] = pd.read_csv(f) if f.exists() else None
    if out[ORIG] is None or out[FLIP] is None:
        return None, None
    lines.append("## Бенч моделей, режим A: медианы по 69 акциям\n")
    lines.append("8 классов моделей x 5 окон обучения, сигналы бенча, "
                 "медианные net_pnl и Sharpe по акциям.\n")
    for which in SLICES:
        lines.append(f"### {SLICE_NAME[which]}\n")
        lines.append("| модель | окно | PnL, исх. | PnL, перев. "
                     "| Sharpe, исх. | Sharpe, перев. |")
        lines.append("|---|---|---|---|---|---|")
        for m in MODELS:
            for w in WINDOWS:
                cells = {}
                for tag in (ORIG, FLIP):
                    sub = out[tag]
                    sub = sub[(sub["model"] == m) & (sub["window"] == w)
                              & (sub["slice"] == which)]
                    cells[tag] = (float(sub["net_pnl"].median()),
                                  float(sub["sharpe_raw"].median())) if len(sub) \
                        else (np.nan, np.nan)
                lines.append(f"| {m} | {w} | {cells[ORIG][0]:+.3f} "
                             f"| {cells[FLIP][0]:+.3f} | {cells[ORIG][1]:+.2f} "
                             f"| {cells[FLIP][1]:+.2f} |")
        lines.append("")
    return out[ORIG], out[FLIP]


def bench_heatmap(orig: pd.DataFrame, flip: pd.DataFrame) -> None:
    """Четыре панели на ОДНОЙ цветовой шкале: цвета панелей сопоставимы."""
    grids: dict[tuple[str, str], np.ndarray] = {}
    for tag, df in ((ORIG, orig), (FLIP, flip)):
        for which in ("val", "test"):
            grid = np.full((len(MODELS), len(WINDOWS)), np.nan)
            for i, m in enumerate(MODELS):
                for j, w in enumerate(WINDOWS):
                    sub = df[(df["model"] == m) & (df["window"] == w)
                             & (df["slice"] == which)]
                    if len(sub):
                        grid[i, j] = float(sub["sharpe_raw"].median())
            grids[(tag, which)] = grid
    lim = max(float(np.nanmax(np.abs(g))) for g in grids.values()) or 1.0
    fig, axes = plt.subplots(2, 2, figsize=(9.0, 6.4))
    for row, tag in enumerate((ORIG, FLIP)):
        for col, which in enumerate(("val", "test")):
            ax = axes[row][col]
            grid = grids[(tag, which)]
            ax.imshow(grid, cmap="RdBu", vmin=-lim, vmax=lim, aspect="auto")
            for i in range(len(MODELS)):
                for j in range(len(WINDOWS)):
                    if np.isfinite(grid[i, j]):
                        ax.text(j, i, f"{grid[i, j]:+.2f}", ha="center",
                                va="center", fontsize=6.5, color=INK)
            ax.set_xticks(range(len(WINDOWS)), WINDOWS, fontsize=7)
            ax.set_yticks(range(len(MODELS)), MODELS, fontsize=7)
            ax.tick_params(length=0)
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.set_title(f"{tag}, {SLICE_NAME[which]}", fontsize=9)
    fig.suptitle("Сравнение классов моделей: в ячейке медианный годовой "
                 "Sharpe торговли сигналом модели по 69 акциям "
                 "(позиция \u22121/0/+1, комиссия 3 б.п.).\n"
                 "Строки: класс модели; столбцы: окно обучения в барах "
                 "(expanding = вся история); одна цветовая шкала на все панели",
                 fontsize=10, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIGS / "bench_sharpe_flip.pdf")
    plt.close(fig)
    print("wrote bench_sharpe_flip.pdf")


def _bench_curves(start, stop) -> list[tuple[str, pd.Series, str, str]]:
    """Кривые MCFTRR/IMOEX/RUONIA на отрезке [start, stop], старт с 1."""
    global _BENCH_DF
    if _BENCH_DF is None:
        _BENCH_DF = pd.read_csv(BENCH_CSV, index_col=0, parse_dates=True)
    sub = _BENCH_DF.loc[(_BENCH_DF.index >= start) & (_BENCH_DF.index <= stop)]
    out = []
    if not len(sub):
        return out
    for col, (label, c, ls) in BENCH_STYLE.items():
        r = sub[col].copy()
        r.iloc[0] = 0.0
        out.append((label, (1.0 + r).cumprod(), c, ls))
    return out


def _headroom(ax, frac: float = 0.35) -> None:
    """Резерв места под легенду сверху панели."""
    lo, hi = ax.get_ylim()
    ax.set_ylim(lo, hi + (hi - lo) * frac)


def _panel_grid(avail: list[str]):
    ncols = 2
    nrows = (len(avail) + 1) // ncols
    fig, axes = plt.subplots(nrows, ncols, figsize=(9.0, 2.4 * nrows),
                             sharex=True)
    return fig, np.atleast_2d(axes)


def _finish_panels(fig, axes, n_used: int, title: str, name: str) -> None:
    for ax in axes.flat[n_used:]:
        ax.axis("off")
    loc = mdates.AutoDateLocator(minticks=3, maxticks=6)
    for ax in axes.flat[:n_used]:
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m.%y"))
    fig.suptitle(title, fontsize=10, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(FIGS / name)
    plt.close(fig)
    print(f"wrote {name}")


def portfolio_equity() -> None:
    """Эквити портфеля mddew по срезам; эквити каждого среза стартует с 1."""
    from ts_alpha.metrics import slice_mask
    avail = [r for r in RUNS if _pair_dirs(r) is not None and
             (ROOT / "experiments" / f"{r}_flip/portfolio/mddew_daily.parquet").exists()]
    for which in SLICES:
        fig, axes = _panel_grid(avail)
        for ax, run in zip(axes.flat, avail):
            pair = _pair_dirs(run)
            span = None
            for tag, base, c in ((ORIG, pair[0], C_ORIG), (FLIP, pair[1], C_FLIP)):
                f = base / "portfolio/mddew_daily.parquet"
                if not f.exists():
                    continue
                s = pd.read_parquet(f)["combined"]
                s = s[s.ne(0).cummax()].fillna(0.0)
                s = s[slice_mask(s.index, which).values]
                if not len(s):
                    continue
                eq = (1.0 + s).cumprod()
                lbl = ORIG_LBL if tag == ORIG else FLIP_LBL
                ax.plot(eq.index, eq, color=c, lw=1.3,
                        label=f"{lbl}: {eq.iloc[-1] - 1:+.1%}")
                span = (eq.index[0], eq.index[-1])
            for blabel, beq, cb, ls in (_bench_curves(*span) if span else []):
                ax.plot(beq.index, beq, color=cb, lw=0.9, ls=ls,
                        label=f"{blabel}: {beq.iloc[-1] - 1:+.1%}")
            ax.axhline(1.0, color=MUT, lw=0.6)
            ax.set_title(RUN_RU.get(run, run), fontsize=8, loc="left")
            _headroom(ax)
            ax.legend(loc="upper left", frameon=False, fontsize=6, ncol=2,
                      columnspacing=1.1)
        _finish_panels(
            fig, axes, len(avail),
            f"Портфель mddew (режим B), {SLICE_RU[which]}; старт = 1, "
            "комиссия 3 б.п.\n" + FLIP_NOTE,
            f"portfolio_equity_flip_{which}.pdf")


def stock_equity() -> None:
    """Эквити равновзвешенной книги режима A по срезам (общее множество акций)."""
    from ts_alpha.metrics import slice_mask
    mean_pnl = {run: _mean_pnl_pair(run) for run in RUNS}
    avail = [r for r in RUNS if mean_pnl[r]]
    for which in SLICES:
        fig, axes = _panel_grid(avail)
        for ax, run in zip(axes.flat, avail):
            span = None
            for tag, c in ((ORIG, C_ORIG), (FLIP, C_FLIP)):
                s = mean_pnl[run].get(tag)
                if s is None:
                    continue
                s = s[slice_mask(s.index, which).values]
                if not len(s):
                    continue
                eq = (1.0 + s).cumprod()
                lbl = ORIG_LBL if tag == ORIG else FLIP_LBL
                ax.plot(eq.index, eq, color=c, lw=1.3,
                        label=f"{lbl}: {eq.iloc[-1] - 1:+.1%}")
                span = (eq.index[0], eq.index[-1])
            for blabel, beq, cb, ls in (_bench_curves(*span) if span else []):
                ax.plot(beq.index, beq, color=cb, lw=0.9, ls=ls,
                        label=f"{blabel}: {beq.iloc[-1] - 1:+.1%}")
            ax.axhline(1.0, color=MUT, lw=0.6)
            ax.set_title(RUN_RU.get(run, run), fontsize=8, loc="left")
            _headroom(ax)
            ax.legend(loc="upper left", frameon=False, fontsize=6, ncol=2,
                      columnspacing=1.1)
        _finish_panels(
            fig, axes, len(avail),
            "Равновзвешенный портфель всех акций (режим A), "
            f"{SLICE_RU[which]}; старт = 1, комиссия 3 б.п.\n" + FLIP_NOTE,
            f"stock_equity_flip_{which}.pdf")


def stats_note() -> None:
    f = BENCH_FLIP / "stats" / "dsr_best.csv"
    if not f.exists():
        return
    lines.append("## Статслой бенча с перевёрнутым знаком (DSR, "
                 "40 конфигураций)\n")
    lines.append("| срез | лучшая конфигурация | Sharpe | DSR |")
    lines.append("|---|---|---|---|")
    for _, r in pd.read_csv(f).iterrows():
        lines.append(f"| {r['slice']} | {r['best_config']} "
                     f"| {r['sharpe_raw_ann']:+.2f} | {r['dsr']:.2f} |")
    g = BENCH_FLIP / "stats" / "cls_metrics_agg.csv"
    if g.exists():
        cls = pd.read_csv(g)
        lines.append(f"\nБалансная точность по всем ячейкам: медиана "
                     f"{cls['balanced_acc'].median():.3f}, MCC медиана "
                     f"{cls['mcc'].median():+.4f} (случайный уровень 1/3 и 0).\n")


def sanity() -> None:
    lines.append("## Sanity-чек тождества режима A\n")
    lines.append("pnl_flip = -pnl - 2*fee*|dpos|: переворот НЕ зеркалит PnL, "
                 "издержки платятся в обе стороны.\n")
    checked = 0
    for run in ("ts_alpha_v1", "ts_alpha_exp21"):
        pair = _pair_dirs(run)
        if pair is None:
            continue
        for f in sorted((pair[0] / "backtest").glob("stream_*.parquet"))[:3]:
            g = pair[1] / "backtest" / f.name
            if not g.exists():
                continue
            o = pd.read_parquet(f)
            fl = pd.read_parquet(g)
            s = o["s"]
            pos = s.shift(2).fillna(0.0)
            dpos = (s.shift(1).fillna(0.0) - pos).abs()
            ok = bool(np.allclose(fl["pnl_a"], -o["pnl_a"] - 2 * FEE * dpos,
                                  atol=1e-12))
            ok_s = bool((fl["s"] == -o["s"]).all())
            lines.append(f"- {run} / {f.stem}: тождество {'OK' if ok else 'НАРУШЕНО'}, "
                         f"s_flip==-s {'OK' if ok_s else 'НАРУШЕНО'}")
            checked += 1
    if not checked:
        lines.append("- нет пар прогонов для проверки")
    lines.append("")


def conclusions() -> None:
    lines.append("## Выводы\n")
    lines.append(
        "1. **Гипотеза не подтверждена.** На полном периоде переворот хуже "
        "исходного знака у всех десяти фиче-сетов по обоим комбайнерам.\n"
        "2. **VAL 2023–2024 особый срез.** Исходный сигнал там "
        "анти-предсказывал, и переворот поднимает большинство прогонов к нулю "
        "или в слабый плюс. На TEST 2025–2026 эффект не переносится: "
        "устойчивого плюса нет ни у одного комбайнера.\n"
        "3. **Причина арифметическая, а не модельная.** PnL при перевороте не "
        "зеркалится: pnl_flip = -pnl - 2*fee*|dpos|; двойные издержки съедают "
        "выгоду разворота. У моделей нет знакового сигнала ни в прямую, ни в "
        "обратную сторону: балансная точность на случайном уровне, MCC около "
        "нуля, лучшая перевёрнутая ячейка бенча на TEST имеет DSR 0.12.\n")
    lines.append(
        "*Фигуры: figs/portfolio_equity_flip_{full,val,test}.pdf, "
        "figs/stock_equity_flip_{full,val,test}.pdf, "
        "figs/bench_sharpe_flip.pdf. Таблицы: portfolio_flip.csv, "
        "stock_book_flip.csv, per_stock_flip.csv. Прогоны: "
        "experiments/ts_alpha_*_flip, бенч experiments/ts_alpha_bench_flip "
        "(режим B пересимулирован, портфель перевыбирает рукава, поэтому их "
        "результат не является зеркалом исходного по построению).*")


def main() -> None:
    intro()
    portfolio_table()
    stock_book_table()
    stock_table()
    orig, flip = bench_table()
    stats_note()
    sanity()
    conclusions()
    if orig is not None:
        bench_heatmap(orig, flip)
    portfolio_equity()
    stock_equity()
    (OUT / "summary.md").write_text("\n".join(lines))
    print(f"wrote {OUT / 'summary.md'}")


if __name__ == "__main__":
    main()
