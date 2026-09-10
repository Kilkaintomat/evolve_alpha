#!/usr/bin/env python
"""Графики бэктеста top-10/drop-1 и таблица метрик fit/select (exp_15 / exp_16).

Пост-обработка плана 05-07 в стилистике docs/report_src2/make_figs_results.py
(fig_growth_exp14.pdf): для каждого отобранного фактора книга long-only
top-k=10 / drop-n=1 (симулятор factor_portfolio.topk_sim.simulate_topk_dropout,
механика qlib TopkDropoutStrategy, комиссия 3 б.п. с каждой сделки, максимум
одна замена в день, равные доли в момент покупки, свободный остаток без
начисления ставки) прогоняется на двух выборках:
  - подбор (fit) 2014-2019: панель load_panel("train", include_warmup=True),
    начало симуляции 2014-01-01;
  - отбор (select) 2020-2023: панель load_panel("val", include_warmup=True)
    (прогрев — хвост train, это прошлое, утечки нет), начало 2020-01-01.

Артефакты в experiments/exp_N/plots/:
  - backtest_fit.pdf / backtest_select.pdf: кривые роста капитала всех
    отобранных факторов против бенчмарка RUONIA (компаундированная ставка);
  - backtest_<shortid>.png: по фактору — рост капитала и просадка на обеих
    выборках (2x2);
  - metrics_fit_select.json / metrics_fit_select.md: таблица метрик по каждому
    фактору и каждой выборке + строка RUONIA-бенчмарка.

Замок отложенной выборки 2024+: партиция test нигде не запрашивается,
переменные окружения её замка не изменяются (контролируется тестом и грепом
по исходнику). Средняя доля кэша симулятором не выводится; вместо неё в
таблице приводится среднее число позиций (mean_n_held) — зафиксированное
отступление плана.

Запуск (после завершения прогонов, из корня репозитория):
  PYTHONPATH=src .venv/bin/python scripts/plot_tk_backtest.py --exp 15
  PYTHONPATH=src .venv/bin/python scripts/plot_tk_backtest.py --exp 16
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk_postproc as tk  # noqa: E402

from factor_portfolio.topk_sim import simulate_topk_dropout  # noqa: E402
from foundation.market_series import ruonia_daily_rate  # noqa: E402

ANNUAL_DAYS = 252
FEE_NOTE = ("Комиссия 3 б.п. с каждой сделки; максимум одна замена в день; "
            "топ-10 равными долями в момент покупки; свободный остаток без "
            "начисления ставки.")

SPANS: dict[str, tuple[pd.Timestamp, pd.Timestamp]] = {
    "fit": tk.FIT_SPAN,
    "select": tk.SELECT_SPAN,
}
SPAN_TITLES = {"fit": tk.FIT_LABEL, "select": tk.SELECT_LABEL}


def run_span(code: str, panel: pd.DataFrame,
             span: tuple[pd.Timestamp, pd.Timestamp], *,
             k: int = 10, n_drop: int = 1, fee: float = 3e-4) -> dict:
    """Книга top-k/drop-n фактора на выборке; метрики симулятора как есть."""
    F = tk.factor_wide(code, panel)
    return simulate_topk_dropout(F, panel, k=k, n_drop=n_drop, fee=fee,
                                 sim_start=span[0])


def ruonia_stats(panel: pd.DataFrame,
                 span: tuple[pd.Timestamp, pd.Timestamp]) -> dict:
    """Бенчмарк: компаундированная дневная ставка RUONIA на выборке."""
    rate = ruonia_daily_rate(panel)
    rate = tk.slice_span(rate, span)
    equity = (1.0 + rate).cumprod()
    n_days = max(len(equity), 1)
    final = float(equity.iloc[-1]) if len(equity) else 1.0
    return {
        "equity": equity,
        "net_pnl": final - 1.0,
        "cagr": final ** (ANNUAL_DAYS / n_days) - 1.0,
        "days": int(n_days),
    }


def metrics_row(sim: dict) -> dict:
    """Строка таблицы метрик из карточки симулятора (только скаляры)."""
    return {
        "net_pnl": float(sim["net_pnl"]),
        "cagr": float(sim["cagr"]),
        "ruonia_cagr": float(sim["ruonia_cagr"]),
        "sharpe_ruonia_excess": float(sim["sharpe"]),
        "sortino_ruonia_excess": float(sim["sortino"]),
        "calmar": float(sim["calmar"]),
        "mdd": float(sim["max_drawdown"]),
        "ulcer": float(sim["ulcer"]),
        "martin": float(sim["martin"]),
        "turnover_ann": float(sim["turnover_ann"]),
        "swaps": int(sim["swaps"]),
        "mean_n_held": float(sim["mean_n_held"]),
        "fees_total": float(sim["fees_total"]),
        "days": int(sim["days"]),
    }


def fig_growth(exp_name: str, span_key: str, equity_by_sid: dict[str, pd.Series],
               ruonia_eq: pd.Series, out_path: Path | str, *,
               research_only: bool = False) -> None:
    """Кривые роста капитала всех факторов против RUONIA (одна выборка)."""
    tk.setup_house_style()
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    fig.subplots_adjust(left=0.07, right=0.99, top=0.90, bottom=0.24)
    title = (f"{exp_name}: рост капитала книги топ-10 в каждом отобранном "
             f"факторе против RUONIA, {SPAN_TITLES[span_key]}")
    if research_only:
        title += f"\n({tk.RESEARCH_ONLY_NOTE})"
    ax.set_title(title, loc="left", fontsize=12)
    ordered = sorted(equity_by_sid.items(), key=lambda kv: -kv[1].iloc[-1])
    for i, (sid, eq) in enumerate(ordered):
        ax.plot(eq.index, eq.values, lw=1.4, color=tk.COLORS[i % len(tk.COLORS)],
                label=f"{sid} (x{eq.iloc[-1]:.2f})", alpha=0.9)
    ax.plot(ruonia_eq.index, ruonia_eq.values, lw=1.8, color="#555555",
            ls=(0, (2, 2)), label=f"RUONIA, бенчмарк (x{ruonia_eq.iloc[-1]:.2f})")
    ax.set_yscale("log", base=2)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"x{v:g}"))
    ax.set_ylabel("рост капитала, во сколько раз (лог-шкала)")
    fig.legend(loc="lower center", fontsize=8.8, frameon=False, ncol=3,
               bbox_to_anchor=(0.52, 0.005))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.01, 0.16, FEE_NOTE, fontsize=8.2, color="#555")
    fig.savefig(out_path)
    plt.close(fig)


def fig_factor(sid: str, sims: dict[str, dict], out_png: Path | str, *,
               research_only: bool = False) -> None:
    """По фактору: рост капитала и просадка на выборках fit и select (2x2)."""
    tk.setup_house_style()
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 6.8), sharex="col",
                             gridspec_kw={"height_ratios": [2.0, 1.0]})
    for col, span_key in enumerate(("fit", "select")):
        sim = sims.get(span_key)
        ax_eq, ax_dd = axes[0][col], axes[1][col]
        if sim is None:
            ax_eq.set_axis_off()
            ax_dd.set_axis_off()
            continue
        eq = sim["equity"]  # Already based on initial capital 1, before entry fees.
        dd = (eq / eq.cummax() - 1.0) * 100.0
        ax_eq.plot(eq.index, eq.values, lw=1.4, color=tk.COLORS[col])
        ax_eq.set_title(SPAN_TITLES[span_key], fontsize=11)
        ax_eq.set_ylabel("рост капитала, во сколько раз")
        ax_eq.grid(alpha=0.25)
        ax_dd.fill_between(dd.index, dd.values, 0.0, color=tk.NEG_RED, alpha=0.4)
        ax_dd.set_ylabel("просадка, %")
        ax_dd.grid(alpha=0.25)
        ax_dd.tick_params(axis="x", labelsize=8, rotation=30)
    title = f"Фактор {sid}: книга топ-10, рост капитала и просадка"
    if research_only:
        title += f" ({tk.RESEARCH_ONLY_NOTE})"
    fig.suptitle(title, fontsize=12, x=0.01, ha="left")
    fig.text(0.01, 0.005, FEE_NOTE, fontsize=8.2, color="#555")
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def _md_num(v, spec: str) -> str:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "-"
    if x != x:
        return "-"
    return format(x, spec)


def write_tables(exp_name: str, factor_rows: dict[str, dict[str, dict]],
                 ruonia_rows: dict[str, dict], out_json: Path | str,
                 out_md: Path | str, *, k: int, n_drop: int, fee_bps: float,
                 research_only: bool = False) -> None:
    """metrics_fit_select.json + metrics_fit_select.md (обе выборки, RUONIA)."""
    payload = {
        "experiment": exp_name,
        "book": {"k": k, "n_drop": n_drop, "fee_bps": fee_bps,
                 "rule": "long-only top-k/drop-n (механика qlib "
                         "TopkDropoutStrategy), равные доли при покупке, "
                         "свободный остаток без начисления ставки"},
        "spans": {key: f"{span[0].date()}..{span[1].date()}"
                  for key, span in SPANS.items()},
        "research_only": research_only,
        "factors": factor_rows,
        "ruonia": {key: {kk: vv for kk, vv in row.items() if kk != "equity"}
                   for key, row in ruonia_rows.items()},
        "note": ("Средняя доля кэша симулятором не выводится; приводится "
                 "среднее число позиций (mean_n_held)."),
    }
    Path(out_json).write_text(json.dumps(payload, indent=2, ensure_ascii=False,
                                         default=float))

    hdr = ("| Фактор | Выборка | PnL, % | CAGR, % | Sharpe | Sortino | Calmar "
           "| MDD, % | Ulcer | Martin | Оборот, х/год | Замен | Ср. позиций "
           "| Комиссии, % кап. | Дней |")
    sep = "|" + "---|" * 15
    lines = [
        f"# Метрики бэктеста top-{k}/drop-{n_drop}: {exp_name}",
        "",
        f"Выборки: подбор (fit) {SPANS['fit'][0].date()}..{SPANS['fit'][1].date()}, "
        f"отбор (select) {SPANS['select'][0].date()}..{SPANS['select'][1].date()}. "
        f"{FEE_NOTE}",
        "Sharpe и Sortino считаются на доходностях сверх RUONIA; Martin — "
        "(CAGR стратегии минус CAGR RUONIA) / Ulcer index.",
        "Средняя доля кэша симулятором не выводится; приводится среднее число "
        "позиций.",
    ]
    if research_only:
        lines.append(f"Внимание: {tk.RESEARCH_ONLY_NOTE}.")
    lines += ["", hdr, sep]
    for sid in sorted(factor_rows):
        for span_key in ("fit", "select"):
            row = factor_rows[sid].get(span_key)
            if not row:
                continue
            lines.append(
                f"| {sid} | {span_key} "
                f"| {_md_num(row['net_pnl'] * 100, '+.1f')} "
                f"| {_md_num(row['cagr'] * 100, '+.1f')} "
                f"| {_md_num(row['sharpe_ruonia_excess'], '+.2f')} "
                f"| {_md_num(row['sortino_ruonia_excess'], '+.2f')} "
                f"| {_md_num(row['calmar'], '+.2f')} "
                f"| {_md_num(row['mdd'] * 100, '.1f')} "
                f"| {_md_num(row['ulcer'], '.4f')} "
                f"| {_md_num(row['martin'], '+.2f')} "
                f"| {_md_num(row['turnover_ann'], '.1f')} "
                f"| {int(row['swaps'])} "
                f"| {_md_num(row['mean_n_held'], '.1f')} "
                f"| {_md_num(row['fees_total'] * 100, '.2f')} "
                f"| {int(row['days'])} |")
    for span_key in ("fit", "select"):
        r = ruonia_rows.get(span_key)
        if not r:
            continue
        lines.append(
            f"| RUONIA (бенчмарк) | {span_key} "
            f"| {_md_num(r['net_pnl'] * 100, '+.1f')} "
            f"| {_md_num(r['cagr'] * 100, '+.1f')} "
            f"| - | - | - | - | - | - | - | - | - | - | {int(r['days'])} |")
    Path(out_md).write_text("\n".join(lines) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Бэктест top-10/drop-1 отобранных факторов на fit/select.")
    ap.add_argument("--exp", type=int, required=True, help="номер эксперимента (15/16)")
    ap.add_argument("--plots-dir", help="куда класть артефакты (дефолт: experiments/exp_N/plots)")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--n-drop", type=int, default=1)
    ap.add_argument("--fee-bps", type=float, default=3.0)
    ap.add_argument("--top-fallback", type=int, default=5,
                    help="сколько факторов взять из архива, если список отбора пуст")
    a = ap.parse_args()

    from foundation.panel_loader import load_panel

    exp_dir = Path("experiments") / f"exp_{a.exp}"
    out_dir = Path(a.plots_dir) if a.plots_dir else exp_dir / "plots"
    out_dir.mkdir(parents=True, exist_ok=True)
    exp_name = f"exp_{a.exp}"
    fee = a.fee_bps / 10000.0

    factors, research_only = tk.load_selected_factors(
        exp_dir, top_fallback=a.top_fallback)
    if not factors:
        raise SystemExit(f"нет факторов для {exp_dir} (архив пуст?)")

    panels = {"fit": load_panel("train", include_warmup=True),
              "select": load_panel("val", include_warmup=True)}
    ruonia_rows = {key: ruonia_stats(panels[key], SPANS[key]) for key in SPANS}

    factor_rows: dict[str, dict[str, dict]] = {}
    equity: dict[str, dict[str, pd.Series]] = {"fit": {}, "select": {}}
    for f in factors:
        sid = f["short_id"]
        sims: dict[str, dict] = {}
        for span_key in ("fit", "select"):
            sim = run_span(f["code"], panels[span_key], SPANS[span_key],
                           k=a.k, n_drop=a.n_drop, fee=fee)
            sims[span_key] = sim
            equity[span_key][sid] = sim["equity"]
            factor_rows.setdefault(sid, {})[span_key] = metrics_row(sim)
        fig_factor(sid, sims, out_dir / f"backtest_{sid}.png",
                   research_only=research_only)
        print(f"{exp_name} {sid}: fit PnL "
              f"{factor_rows[sid]['fit']['net_pnl']:+.1%}, select PnL "
              f"{factor_rows[sid]['select']['net_pnl']:+.1%}")

    for span_key, fname in (("fit", "backtest_fit.pdf"),
                            ("select", "backtest_select.pdf")):
        fig_growth(exp_name, span_key, equity[span_key],
                   ruonia_rows[span_key]["equity"], out_dir / fname,
                   research_only=research_only)
    write_tables(exp_name, factor_rows, ruonia_rows,
                 out_dir / "metrics_fit_select.json",
                 out_dir / "metrics_fit_select.md",
                 k=a.k, n_drop=a.n_drop, fee_bps=a.fee_bps,
                 research_only=research_only)
    print(f"{exp_name}: backtest_fit.pdf, backtest_select.pdf, "
          f"metrics_fit_select.json/md -> {out_dir}")


if __name__ == "__main__":
    main()
