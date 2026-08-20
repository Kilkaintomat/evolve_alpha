#!/usr/bin/env python
"""Фигуры отчёта серии Э-3 из дневных рядов comparison_e3.

    PYTHONPATH=src .venv/bin/python scripts/series_report_figs.py

Выход: docs/series_report_src/figs/fig_*.pdf. Пропускает фигуры без данных
(до вскрытия теста), идемпотентно.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiments" / "comparison_e3"
EXPERIMENTS = ROOT / "experiments"
FIGS = ROOT / "docs" / "series_report_src" / "figs"
EXPS = [21, 22, 23, 24, 25, 26, 27]
import sys
sys.path.insert(0, str(ROOT / "scripts"))
from series_design import BOOK_EXPS, NATIVE_B2, cell_mark  # noqa: E402

plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3,
                     "pdf.fonttype": 42})

FIT_SHORT = {"f1_net_pnl": "F1 net_pnl", "f2_ic": "F2 IC", "f3_icir": "F3 ICIR",
             "f4_ricir": "F4 ricir", "f5_martin": "F5 martin"}
COLORS = {21: "#2F6DA3", 22: "#C0392B", 23: "#D98A12", 24: "#7A1F12",
          25: "#1E5631", 26: "#5D3A9B", 27: "#2E7D5B"}
BOOK_TITLE = {"b1": "бэктест: книга B1 top-k/drop-n (long-only, top-10/drop-1, 3 бп)",
              "b2": "бэктест: книга B2 бета-нейтральная long-short "
                    "(хвосты 10/10, drop-1, гросс 1.0)"}


def _bench_daily() -> pd.DataFrame | None:
    p = BASE / "benchmarks_daily.csv"
    if not p.is_file():
        return None
    return pd.read_csv(p, index_col=0, parse_dates=True)


def add_benchmarks(ax, index: pd.DatetimeIndex) -> None:
    """RUONIA и IMOEX на окне графика, нормировка на 1 в первом баре окна."""
    bd = _bench_daily()
    if bd is None or not len(index):
        return
    win = bd.reindex(bd.index[(bd.index >= index[0]) & (bd.index <= index[-1])])
    if not len(win):
        return
    for col, style, color, label in (
            ("ruonia_equity", "--", "#444444", "RUONIA"),
            ("imoex_equity", "-.", "#7f8790", "IMOEX (mcftrr)")):
        s = win[col] / win[col].iloc[0]
        ax.plot(s.index, s.values, ls=style, color=color, lw=1.6, zorder=2,
                label=f"{label} (x{s.iloc[-1]:.2f})")


def _label(e: int, book: str = "b1") -> str:
    meta = json.loads((EXPERIMENTS / f"exp_{e}" / "run_meta.json").read_text())
    fit = FIT_SHORT.get(meta.get("fitness"), meta.get("fitness"))
    return f"{fit} (exp_{e}){cell_mark(e, book)}"


def _equity(path: Path) -> pd.Series | None:
    if not path.is_file():
        return None
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    col = "equity" if "equity" in df.columns else df.columns[-1]
    s = pd.to_numeric(df[col], errors="coerce").dropna()
    return s / s.iloc[0] if len(s) else None


def fig_cells(part: str, book: str, fname_part: str) -> None:
    """Кривые капитала клеток одной книги на одной выборке.

    B1: только exp_21..25 (эволюция под B1). B2: B2-бэктест архивов 21..25 плюс
    exp_26/27 (эволюция под B2, выделены штрихом)."""
    exps = BOOK_EXPS[book]
    if part == "test":
        paths = {e: EXPERIMENTS / f"exp_{e}" / "champion" /
                 ("daily_holdout[close].csv" if book == "b1" else "daily_holdout[B2].csv")
                 for e in exps}
    elif part == "full":
        # полный research-период: B1 из проверочного full-прогона карт, B2 из стадии 3
        paths = {e: (BASE / "partition_cards" / f"exp_{e}_daily_full[close].csv"
                     if book == "b1"
                     else EXPERIMENTS / f"exp_{e}" / "champion" / "daily_research[B2].csv")
                 for e in exps}
    else:
        tag = f"{part}[close]" if book == "b1" else f"{part}[B2]"
        paths = {e: BASE / "partition_cards" / f"exp_{e}_daily_{tag}.csv" for e in exps}
    fig, ax = plt.subplots(figsize=(9, 4.6))
    drawn, idx = 0, None
    for e in exps:
        s = _equity(paths[e])
        if s is None:
            continue
        ls = (0, (5, 1.5)) if e in NATIVE_B2 else "-"
        ax.plot(s.index, s.values, lw=1.4, color=COLORS[e], ls=ls,
                label=_label(e, book))
        idx = s.index if idx is None or len(s.index) > len(idx) else idx
        drawn += 1
    if not drawn:
        plt.close(fig)
        return
    add_benchmarks(ax, idx)
    if part in ("train", "full"):
        ax.set_yscale("log")
    ax.set_title(BOOK_TITLE[book], fontsize=8)
    ax.set_ylabel("капитал, старт = 1" + (" (лог)" if part in ("train", "full") else ""))
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(FIGS / f"fig_cells_{fname_part}_{book}.pdf")
    plt.close(fig)
    print(f"fig_cells_{fname_part}_{book}.pdf ({drawn} кривых)")


def fig_combiners(part: str, exp_focus: int, book: str) -> None:
    """Кривые капитала рук-комбайнеров одного эксперимента."""
    cdir = BASE / "combiners" / f"exp_{exp_focus}"
    if not cdir.is_dir():
        return
    suffix = f"__{part}" + ("[close].csv" if book == "b1" else "[B2].csv")
    fig, ax = plt.subplots(figsize=(9, 4.6))
    drawn = 0
    # не glob: скобки в имени файла читаются глобом как класс символов
    files = sorted(p for p in cdir.iterdir()
                   if p.name.startswith("daily_") and p.name.endswith(suffix))
    idx = None
    for p in files:
        arm = p.name.split("daily_")[1].split("__")[0]
        s = _equity(p)
        if s is None:
            continue
        lw, alpha = (2.2, 1.0) if arm == "equal_rank" else (1.2, 0.85)
        ax.plot(s.index, s.values, lw=lw, alpha=alpha, label=arm)
        idx = s.index if idx is None or len(s.index) > len(idx) else idx
        drawn += 1
    if not drawn:
        plt.close(fig)
        return
    add_benchmarks(ax, idx)
    ax.set_title(BOOK_TITLE[book] + f"; комбайнеры exp_{exp_focus}", fontsize=8)
    ax.set_ylabel("капитал, старт = 1")
    ax.legend(fontsize=7, ncol=3)
    fig.tight_layout()
    fig.savefig(FIGS / f"fig_comb_exp{exp_focus}_{part}_{book}.pdf")
    plt.close(fig)
    print(f"fig_comb_exp{exp_focus}_{part}_{book}.pdf ({drawn} рук)")


def fig_val_test_scatter() -> None:
    """Подтверждение val -> test: точка на клетку и на руку, обе книги, по pnl."""
    conf = BASE / "test_confirmation.json"
    if not conf.is_file():
        return
    frozen = json.loads((BASE / "frozen_choices.json").read_text())
    cells_val = pd.DataFrame.from_dict(frozen["cells"], orient="index")
    cells_val.index = cells_val.index.astype(int)
    rows = []
    for e in EXPS:
        t = EXPERIMENTS / f"exp_{e}" / "champion" / "test_metrics.json"
        if not t.is_file():
            continue
        tm = json.loads(t.read_text())
        rows.append({"exp": e,
                     "b1_val": cells_val.loc[e, "b1_pnl"],
                     "b1_test": (tm.get("holdout_close") or {}).get("net_pnl"),
                     "b2_val": cells_val.loc[e, "b2_pnl"],
                     "b2_test": (tm.get("holdout_b2") or {}).get("net_pnl")})
    if not rows:
        return
    df = pd.DataFrame(rows)
    bench = {}
    bj = BASE / "benchmarks.json"
    if bj.is_file():
        bench = json.loads(bj.read_text()).get("windows", {})
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2))
    for ax, book, tag in ((axes[0], "b1", BOOK_TITLE["b1"]),
                          (axes[1], "b2", BOOK_TITLE["b2"])):
        sub = df[df["exp"].isin(BOOK_EXPS[book])]
        ax.scatter(sub[f"{book}_val"], sub[f"{book}_test"], s=28,
                   c=[COLORS[e] for e in sub["exp"]])
        for _, r in sub.iterrows():
            ax.annotate(f"exp_{int(r['exp'])}", (r[f"{book}_val"], r[f"{book}_test"]),
                        fontsize=7, xytext=(3, 3), textcoords="offset points")
        for bname, marker in (("imoex", "x"), ("ruonia", "+")):
            v = (bench.get("val") or {}).get(bname, {}).get("net_pnl")
            t = (bench.get("test") or {}).get(bname, {}).get("net_pnl")
            if v is not None and t is not None:
                ax.scatter([v], [t], marker=marker, s=60, color="#444444")
                ax.annotate(bname.upper(), (v, t), fontsize=7,
                            xytext=(3, -8), textcoords="offset points", color="#444444")
        ax.axhline(0, color="black", lw=0.7)
        ax.set_xlabel("PnL на val")
        ax.set_ylabel("PnL на test")
        ax.set_title(tag, fontsize=7)
    fig.tight_layout()
    fig.savefig(FIGS / "fig_val_test_scatter.pdf")
    plt.close(fig)
    print("fig_val_test_scatter.pdf")


def _cells_pnl_mdd() -> "pd.DataFrame | None":
    """PnL и MDD клеток на val и test обеих книг из карт и test_metrics."""
    rows = []
    for e in EXPS:
        d = BASE / "partition_cards" / f"exp_{e}.json"
        t = EXPERIMENTS / f"exp_{e}" / "champion" / "test_metrics.json"
        if not d.is_file():
            continue
        dj = json.loads(d.read_text())
        row = {"exp": e,
               "b1_val_pnl": dj["val"]["b1_close"]["net_pnl"],
               "b1_val_mdd": dj["val"]["b1_close"]["max_drawdown"],
               "b2_val_pnl": dj["val"]["b2"]["net_pnl"],
               "b2_val_mdd": dj["val"]["b2"]["max_drawdown"]}
        if t.is_file():
            tj = json.loads(t.read_text())
            b1, b2 = tj.get("holdout_close") or {}, tj.get("holdout_b2") or {}
            row |= {"b1_test_pnl": b1.get("net_pnl"), "b1_test_mdd": b1.get("max_drawdown"),
                    "b2_test_pnl": b2.get("net_pnl"), "b2_test_mdd": b2.get("max_drawdown")}
        rows.append(row)
    return pd.DataFrame(rows).set_index("exp") if rows else None


def fig_val_test_bars(metric: str) -> None:
    """Парные столбцы val/test по клеткам, обе книги; линии бенчмарков."""
    df = _cells_pnl_mdd()
    if df is None:
        return
    bench = {}
    bj = BASE / "benchmarks.json"
    if bj.is_file():
        bench = json.loads(bj.read_text()).get("windows", {})
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    key = {"pnl": "net_pnl", "mdd": "max_drawdown"}[metric]
    for ax, book in ((axes[0], "b1"), (axes[1], "b2")):
        exps = [e for e in BOOK_EXPS[book] if e in df.index]
        x = range(len(exps))
        v = [df.loc[e, f"{book}_val_{metric}"] for e in exps]
        t = [df.loc[e, f"{book}_test_{metric}"] for e in exps]
        ax.bar([i - 0.18 for i in x], v, width=0.36, label="val 2023-2024",
               color="#8AA9C4")
        ax.bar([i + 0.18 for i in x], [x if x == x else 0 for x in t], width=0.36,
               label="test 2025+", color="#2F5D8A")
        for name, color in (("ruonia", "#444444"), ("imoex", "#9AA0A6")):
            bv = (bench.get("test") or {}).get(name, {}).get(key)
            if metric == "pnl" and bv is not None:
                ax.axhline(bv, ls="--", lw=1.2, color=color,
                           label=f"{name.upper()} на test")
        ax.set_xticks(list(x))
        ax.set_xticklabels([_label(e, book).split(" (")[0] + f"\n(exp_{e})"
                            for e in exps], fontsize=6.5)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(BOOK_TITLE[book], fontsize=7)
        ax.yaxis.set_major_formatter(lambda val, _: f"{val:.0%}")
        ax.legend(fontsize=7)
    metric_ru = "накопленная доходность" if metric == "pnl" else "максимальная просадка"
    fig.suptitle(f"Клетки на val и test: {metric_ru}", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(FIGS / f"fig_val_test_bars_{metric}.pdf")
    plt.close(fig)
    print(f"fig_val_test_bars_{metric}.pdf")


def fig_v1_vs_v2_bars() -> None:
    """Медианный PnL руки на test: v1 против v2, обе книги."""
    rows = []
    for e in EXPS:
        for ver, cdir, pat in (("v1", BASE / "combiners" / f"exp_{e}", "*__test.json"),
                               ("v2", BASE / "combiners_wf" / f"exp_{e}", "*.json")):
            if not cdir.is_dir():
                continue
            for p in sorted(cdir.glob(pat)):
                r = json.loads(p.read_text())
                if "arm" not in r:
                    continue
                if ver == "v1":
                    b1, b2 = r["b1"]["net_pnl"], r["b2"]["net_pnl"]
                else:
                    b1 = (r.get("test_b1") or {}).get("net_pnl")
                    b2 = (r.get("test_b2") or {}).get("net_pnl")
                rows.append({"ver": ver, "exp": e, "arm": r["arm"],
                             "b1": b1, "b2": b2})
    if not rows:
        return
    df = pd.DataFrame(rows)
    arm_order = ["equal_rank", "ic_blend", "ridge", "elasticnet", "lightgbm",
                 "xgboost", "logreg", "lambdarank", "lstm", "gru", "alstm"]
    arms = [a for a in arm_order if a in set(df["arm"])]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    for ax, book in ((axes[0], "b1"), (axes[1], "b2")):
        sub = df[df["exp"].isin(BOOK_EXPS[book])]
        med = sub.groupby(["arm", "ver"])[book].median()
        x = range(len(arms))
        v1 = [med.get((a, "v1"), float("nan")) for a in arms]
        v2 = [med.get((a, "v2"), float("nan")) for a in arms]
        ax.bar([i - 0.18 for i in x], v1, width=0.36,
               label="v1: статичный фит на TRAIN", color="#1E5631")
        ax.bar([i + 0.18 for i in x], v2, width=0.36,
               label="v2: walkforward 100/30/30 + Optuna", color="#D98A12")
        ax.set_xticks(list(x))
        ax.set_xticklabels(arms, rotation=45, ha="right", fontsize=7)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(BOOK_TITLE[book], fontsize=7)
        ax.yaxis.set_major_formatter(lambda val, _: f"{val:.0%}")
        ax.legend(fontsize=7)
    fig.suptitle("Комбайнеры на test: медианный PnL руки по клеткам своей книги",
                 fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(FIGS / "fig_v1_vs_v2_test_bars.pdf")
    plt.close(fig)
    print("fig_v1_vs_v2_test_bars.pdf")


def main() -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    for part in ("train", "val", "test", "full"):
        for book in ("b1", "b2"):
            fig_cells(part, book, part)
    frozen_p = BASE / "frozen_choices.json"
    focus = {21, 23}
    if frozen_p.is_file():
        f = json.loads(frozen_p.read_text())
        focus |= {f["best_cell"]["b1_by_pnl"], f["best_cell"]["b2_by_pnl"]}
    for e in sorted(focus):
        for part in ("val", "test"):
            for book in ("b1", "b2"):
                fig_combiners(part, e, book)
    fig_val_test_scatter()
    fig_val_test_bars("pnl")
    fig_val_test_bars("mdd")
    fig_v1_vs_v2_bars()


if __name__ == "__main__":
    main()
