#!/usr/bin/env python
"""IC decay и устойчивость отобранных факторов (exp_15 / exp_16, план 05-07).

Для каждого отобранного фактора (selection_no_cluster.json; фолбэк — топ архива
по фитнесу с пометкой research-only) строит:
  - ic_decay_<shortid>.png: RankIC по горизонтам прогноза, две кривые —
    подбор 2014-2019 (fit) и отбор 2020-2023 (select), 95-процентные
    доверительные полосы по Ньюи-Уэсту (ядро Бартлетта, ширина окна по
    factor_research.pool.nw_lags_for), нулевая горизонталь;
  - stability_<shortid>.png: три панели устойчивости — годовые средние RankIC
    столбцами (цвет по знаку), скользящее 63-дневное среднее RankIC с нулевой
    линией и границей выборок, карточка статистических тестов из
    stage2_report.json (полными словами);
  - ic_decay_all.png: сводный график fit-кривых всех факторов; PBO пула
    (CSCV) — в подписи.

Таргет IC — доходность сверх RUONIA: режим ruonia_excess выставляется в
main() через os.environ.setdefault (значение по умолчанию контура; на уровне
модуля окружение не трогается, чтобы импорт из тестов не влиял на другие
процессы). Панели: load_panel("train", include_warmup=True) для fit и
load_panel("val", include_warmup=True) для select; отложенная выборка 2024+
не запрашивается, переменные окружения её замка не изменяются.

Запуск (после завершения прогонов, из корня репозитория):
  PYTHONPATH=src .venv/bin/python scripts/plot_ic_decay.py --exp 15
  PYTHONPATH=src .venv/bin/python scripts/plot_ic_decay.py --exp 16
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk_postproc as tk  # noqa: E402

from foundation.eval_protocol import EVAL_PROTOCOL  # noqa: E402
from factor_research.ic_metrics import ic_series  # noqa: E402
from factor_research.pool import nw_lags_for  # noqa: E402

DEFAULT_HORIZONS = (1, 2, 3, 5, 10, 20, 40)
ROLL_WINDOW = 63


def nw_se(ics: pd.Series | np.ndarray) -> float:
    """Стандартная ошибка среднего IC по Ньюи-Уэсту (ядро Бартлетта).

    Дневные IC автокоррелированы (перекрывающиеся горизонты прогноза), поэтому
    наивная ошибка std/sqrt(T) занижена. Долгосрочная дисперсия
    lrv = g0 + 2*sum_l (1 - l/(L+1)) * g_l; ширина окна L — по правилу
    nw_lags_for (плагин Ньюи-Уэста с полом Эндрюса), как в stage-2.
    """
    s = np.asarray(pd.Series(ics).dropna(), dtype=float)
    t = len(s)
    if t < 10:
        return float("nan")
    lags = nw_lags_for(s)
    d = s - s.mean()
    lrv = float((d * d).mean())
    for lag in range(1, lags + 1):
        g = float((d[lag:] * d[:-lag]).mean())
        lrv += 2.0 * (1.0 - lag / (lags + 1.0)) * g
    return float(np.sqrt(max(lrv, 0.0) / t))


def span_ic_series(factor: pd.DataFrame, target: pd.DataFrame, horizon: int, *,
                   skip_bars: int | None = None,
                   span: tuple[pd.Timestamp, pd.Timestamp] | None = None,
                   ) -> pd.Series:
    """Дневная серия RankIC фактора против таргета на горизонте *horizon*.

    Сдвиг таргета = skip_bars + horizon (протокол исполнения: решение в t,
    сделка по закрытию t+1, первый заработанный бар t+2 при horizon=1).
    span ограничивает серию границами выборки (прогрев не попадает в статистику).
    """
    if skip_bars is None:
        skip_bars = EVAL_PROTOCOL.ic_skip_bars
    ics = ic_series(factor, target.shift(-(skip_bars + horizon)), method="spearman")
    if span is not None:
        ics = tk.slice_span(ics, span)
    return ics


def decay_table(factor: pd.DataFrame, target: pd.DataFrame,
                horizons: tuple[int, ...] = DEFAULT_HORIZONS, *,
                skip_bars: int | None = None,
                span: tuple[pd.Timestamp, pd.Timestamp] | None = None,
                ) -> pd.DataFrame:
    """Таблица IC decay: mean / lo / hi (95% Ньюи-Уэст) / n по горизонтам."""
    rows = []
    for h in horizons:
        ics = span_ic_series(factor, target, h, skip_bars=skip_bars, span=span)
        mu = float(ics.mean()) if len(ics) else float("nan")
        half = 1.96 * nw_se(ics)
        rows.append({"horizon": int(h), "mean": mu,
                     "lo": mu - half, "hi": mu + half, "n": int(len(ics))})
    return pd.DataFrame(rows).set_index("horizon")


def fig_ic_decay(short_id: str, table_fit: pd.DataFrame, table_select: pd.DataFrame,
                 out_png: Path | str, *, research_only: bool = False) -> None:
    """График IC decay одного фактора: кривые fit и select с полосами."""
    tk.setup_house_style()
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    for label, tbl, color in ((tk.FIT_LABEL, table_fit, tk.COLORS[0]),
                              (tk.SELECT_LABEL, table_select, tk.COLORS[1])):
        ax.plot(tbl.index, tbl["mean"], marker="o", lw=1.6, color=color, label=label)
        ax.fill_between(tbl.index, tbl["lo"], tbl["hi"], color=color,
                        alpha=0.15, linewidth=0)
    ax.axhline(0.0, color=tk.GREY, lw=1.0)
    ax.set_xlabel("горизонт прогноза, торговые дни")
    ax.set_ylabel("RankIC (ранговая корреляция Спирмена)")
    title = f"IC decay, фактор {short_id}: RankIC по горизонтам прогноза"
    if research_only:
        title += f"\n({tk.RESEARCH_ONLY_NOTE})"
    ax.set_title(title, loc="left", fontsize=12)
    ax.legend(fontsize=9, frameon=False)
    fig.text(0.01, 0.005,
             "Таргет — доходность сверх RUONIA. Полоса — 95-процентный "
             "доверительный интервал среднего RankIC (Ньюи-Уэст).",
             fontsize=8.2, color="#555")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def fig_ic_decay_all(tables_fit: dict[str, pd.DataFrame], out_png: Path | str, *,
                     pool_pbo: float | None = None,
                     research_only: bool = False) -> None:
    """Сводный график: fit-кривые IC decay всех факторов; PBO пула в подписи."""
    tk.setup_house_style()
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    for k, (sid, tbl) in enumerate(sorted(tables_fit.items())):
        ax.plot(tbl.index, tbl["mean"], marker="o", lw=1.4,
                color=tk.COLORS[k % len(tk.COLORS)], label=sid)
    ax.axhline(0.0, color=tk.GREY, lw=1.0)
    ax.set_xlabel("горизонт прогноза, торговые дни")
    ax.set_ylabel("RankIC (ранговая корреляция Спирмена)")
    title = "IC decay всех отобранных факторов, выборка подбора 2014-2019"
    if research_only:
        title += f"\n({tk.RESEARCH_ONLY_NOTE})"
    ax.set_title(title, loc="left", fontsize=12)
    ax.legend(fontsize=8, frameon=False, ncol=2)
    caption = "Таргет — доходность сверх RUONIA."
    if pool_pbo is not None and pool_pbo == pool_pbo:
        caption += (f" PBO пула (CSCV) на окне отбора: {pool_pbo:.2f} "
                    "(вероятность переобучения при выборе лучшего из пула).")
    fig.text(0.01, 0.005, caption, fontsize=8.2, color="#555")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def _fmt(v, spec: str = "+.2f") -> str:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return "нет данных"
    if x != x:
        return "нет данных"
    return format(x, spec)


def _stage2_card_lines(row: dict | None) -> list[str]:
    """Карточка статистических тестов полными словами (без сокращений)."""
    if not row:
        return ["Отчёт stage-2 недоступен:",
                "карточка тестов будет заполнена",
                "после прогона run_stage2 по эксперименту."]
    year_frac = row.get("ic_year_sign_frac_full", row.get("year_sign_frac"))
    roll_frac = row.get("ic_roll_pos_frac_full", row.get("roll_pos_frac"))
    lines = [
        f"t-статистика Ньюи-Уэста (окно отбора): {_fmt(row.get('ic_tstat_nw'))}",
        f"Deflated Sharpe (вероятность не-случайности): {_fmt(row.get('deflated_sharpe'), '.2f')}",
        f"Доля лет со знаком большинства: {_fmt(year_frac, '.2f')}",
        f"Доля положительных скользящих окон (63 дня): {_fmt(roll_frac, '.2f')}",
        f"Ранговая автокорреляция фактора: {_fmt(row.get('rank_autocorr'), '.3f')}",
        "Проверка на утечку данных: "
        + ("нарушений не найдено" if row.get("leak_ok") else "есть замечания"),
        "Гейт допуска stage-2: "
        + ("пройден" if row.get("admissible") else "не пройден"),
    ]
    return lines


def fig_stability(short_id: str, ics_daily: pd.Series, stage2_row: dict | None,
                  out_png: Path | str, *, roll_window: int = ROLL_WINDOW,
                  research_only: bool = False) -> None:
    """Фигура устойчивости фактора: годовые IC, скользящее среднее, карточка тестов."""
    tk.setup_house_style()
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4),
                             gridspec_kw={"width_ratios": [1.0, 1.5, 1.2]})
    ax_year, ax_roll, ax_card = axes

    annual = ics_daily.groupby(ics_daily.index.year).mean()
    colors = [tk.POS_GREEN if v > 0 else tk.NEG_RED for v in annual.values]
    ax_year.bar(annual.index.astype(int), annual.values, color=colors, width=0.7)
    ax_year.axhline(0.0, color=tk.GREY, lw=1.0)
    ax_year.set_title("Годовые средние RankIC", fontsize=11)
    ax_year.tick_params(labelsize=8, axis="x", rotation=45)

    roll = ics_daily.rolling(roll_window, min_periods=roll_window // 2).mean()
    ax_roll.plot(roll.index, roll.values, lw=1.2, color=tk.COLORS[0])
    ax_roll.axhline(0.0, color=tk.GREY, lw=1.0)
    ax_roll.axvline(tk.SELECT_SPAN[0], color=tk.NEG_RED, lw=1.0, ls=(0, (5, 3)))
    ax_roll.set_title(f"Скользящее среднее RankIC, окно {roll_window} дней",
                      fontsize=11)
    ax_roll.tick_params(labelsize=8)
    ymax = np.nanmax(np.abs(roll.values)) if roll.notna().any() else 0.05
    ax_roll.text(tk.FIT_SPAN[0], ymax * 1.02, "подбор 2014-2019",
                 fontsize=8, color="#555", va="bottom")
    ax_roll.text(tk.SELECT_SPAN[0], ymax * 1.02, " отбор 2020-2023",
                 fontsize=8, color="#555", va="bottom")

    ax_card.axis("off")
    ax_card.set_title("Статистические тесты (stage-2)", fontsize=11)
    ax_card.text(0.0, 0.92, "\n".join(_stage2_card_lines(stage2_row)),
                 fontsize=9.2, va="top", ha="left",
                 transform=ax_card.transAxes, linespacing=1.9)

    title = (f"Устойчивость фактора {short_id}: RankIC по годам, "
             "скользящее среднее и тесты stage-2")
    if research_only:
        title += f" ({tk.RESEARCH_ONLY_NOTE})"
    fig.suptitle(title, fontsize=12, x=0.01, ha="left")
    fig.text(0.01, 0.005,
             "Таргет — доходность сверх RUONIA; выборки: подбор 2014-2019 и "
             "отбор 2020-2023.", fontsize=8.2, color="#555")
    fig.subplots_adjust(left=0.06, right=0.99, top=0.82, bottom=0.16, wspace=0.28)
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def spliced_daily_ics(factor_fit: pd.DataFrame, target_fit: pd.DataFrame,
                      factor_sel: pd.DataFrame, target_sel: pd.DataFrame, *,
                      horizon: int | None = None) -> pd.Series:
    """Дневная серия RankIC 2014-2023: fit-спан из train-панели, select — из val.

    Прогревные даты val-панели (хвост 2019 года) отбрасываются срезом по
    границам выборок, поэтому дублирования дат нет.
    """
    if horizon is None:
        horizon = EVAL_PROTOCOL.horizon_bars
    ics_fit = span_ic_series(factor_fit, target_fit, horizon, span=tk.FIT_SPAN)
    ics_sel = span_ic_series(factor_sel, target_sel, horizon, span=tk.SELECT_SPAN)
    return pd.concat([ics_fit, ics_sel]).sort_index()


def main() -> None:
    # Режим таргета контура: доходность сверх RUONIA (05-04). setdefault — в
    # main(), а не на импорте модуля: импорт из тестов не должен менять
    # окружение процесса.
    os.environ.setdefault("ALPHA_TARGET_MODE", "ruonia_excess")

    ap = argparse.ArgumentParser(
        description="IC decay и устойчивость отобранных факторов (exp_15/exp_16).")
    ap.add_argument("--exp", type=int, required=True, help="номер эксперимента (15/16)")
    ap.add_argument("--plots-dir", help="куда класть png (дефолт: experiments/exp_N/plots)")
    ap.add_argument("--horizons", default=",".join(map(str, DEFAULT_HORIZONS)),
                    help="горизонты прогноза в барах, через запятую")
    ap.add_argument("--top-fallback", type=int, default=5,
                    help="сколько факторов взять из архива, если список отбора пуст")
    a = ap.parse_args()

    from foundation.panel_loader import load_panel
    from foundation.market_series import ic_target

    exp_dir = Path("experiments") / f"exp_{a.exp}"
    out_dir = Path(a.plots_dir) if a.plots_dir else exp_dir / "plots"
    out_dir.mkdir(parents=True, exist_ok=True)
    horizons = tuple(int(x) for x in a.horizons.split(","))

    factors, research_only = tk.load_selected_factors(
        exp_dir, top_fallback=a.top_fallback)
    if not factors:
        raise SystemExit(f"нет факторов для {exp_dir} (архив пуст?)")
    stage2 = tk.load_stage2(exp_dir)
    pool_pbo = (stage2 or {}).get("pool_pbo")

    panel_fit = load_panel("train", include_warmup=True)
    panel_sel = load_panel("val", include_warmup=True)
    ret_fit = panel_fit["ret"].unstack("secid")
    ret_sel = panel_sel["ret"].unstack("secid")
    target_fit = ic_target(ret_fit, panel_fit,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    target_sel = ic_target(ret_sel, panel_sel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars)

    tables_fit: dict[str, pd.DataFrame] = {}
    for f in factors:
        sid = f["short_id"]
        F_fit = tk.factor_wide(f["code"], panel_fit).reindex(columns=ret_fit.columns)
        F_sel = tk.factor_wide(f["code"], panel_sel).reindex(columns=ret_sel.columns)
        tbl_fit = decay_table(F_fit, target_fit, horizons, span=tk.FIT_SPAN)
        tbl_sel = decay_table(F_sel, target_sel, horizons, span=tk.SELECT_SPAN)
        tables_fit[sid] = tbl_fit
        fig_ic_decay(sid, tbl_fit, tbl_sel, out_dir / f"ic_decay_{sid}.png",
                     research_only=research_only)
        ics_daily = spliced_daily_ics(F_fit, target_fit, F_sel, target_sel)
        fig_stability(sid, ics_daily, tk.stage2_row_for(stage2, sid),
                      out_dir / f"stability_{sid}.png",
                      research_only=research_only)
        print(f"exp_{a.exp} {sid}: IC decay + устойчивость -> {out_dir}")

    fig_ic_decay_all(tables_fit, out_dir / "ic_decay_all.png",
                     pool_pbo=pool_pbo, research_only=research_only)
    print(f"exp_{a.exp}: сводный ic_decay_all.png -> {out_dir}")


if __name__ == "__main__":
    main()
