# -*- coding: utf-8 -*-
"""Фигуры результатов exp_11/exp_12: рост отобранных факторов и смеси на 2014–2026.

Требует вскрытого холдаута (ALPHA_PARTITION=test выставляется внутри). Каждая линия —
упрощённая доллар-нейтральная книга (хвосты 20/60/20, комиссия 3 б.п., стоимость шорта
RUONIA+2%, полный дивиденд по шорту) на сквозной панели train+val+test; смесь — тот же
rolling-ICIR комбайнер, что в stage3. Запуск из корня репо:
  PREVIEW_DIR=... .venv/bin/python docs/report_src2/make_figs_results.py
"""
import json
import os
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PREVIEW = os.environ.get("PREVIEW_DIR")

os.environ["ALPHA_PARTITION"] = "test"        # холдаут уже вскрыт stage3 (RUNBOOK 2026-07-10)
os.environ.setdefault("ALPHA_BOOK", "long_short")
os.environ.setdefault("ALPHA_WEIGHTS", "signal")
os.environ.setdefault("ALPHA_SIGNAL_TAIL", "0.2")
# конвенция фондирования evolve_strategies (RUNBOOK 2026-07-10): займ бумаг бесплатный,
# плата за занятый капитал сидит в haircut ставки полной книги; упрощённая книга без carry
os.environ.setdefault("ALPHA_BORROW_SPREAD", "0")
os.environ.setdefault("ALPHA_RUONIA_HAIRCUT", "2")
os.environ.setdefault("ALPHA_SHORT_CARRY", "none")
# LINEAR_ALPHA=1: линейная альфа — капитал считается занятым в long-short книге,
# процентный слой (полная книга «кэш + альфа») на графики не выводится; строится
# сводный график топ-3 одиночных факторов и трёх смесей
LINEAR = os.environ.get("LINEAR_ALPHA", "0").strip().lower() not in ("0", "", "false", "no")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel                      # noqa: E402
from foundation.holdout_lock import require_unlocked                # noqa: E402

# this figure reads the 2024+ sample: refuse unless the stage-3 pipeline already
# opened the holdout once for each experiment plotted (turns the RUNBOOK comment
# above into an enforced precondition instead of a hopeful note).
for _exp in (11, 12, 13):
    require_unlocked(_exp)
from foundation.market_series import market_return, market_clean_enabled  # noqa: E402
from foundation.eval_protocol import EVAL_PROTOCOL                  # noqa: E402
from factor_research.ic_metrics import residualize_returns, ic_series  # noqa: E402
from factor_portfolio.backtest import run_long_short                # noqa: E402
from factor_portfolio import ls_frictions as fr                     # noqa: E402
from factor_portfolio.combiner import _xs_zscore                    # noqa: E402

for p in ["PTSerif-Regular.ttf", "PTSerif-Bold.ttf", "PTSerif-Italic.ttf"]:
    fm.fontManager.addfont(str(HERE / "fonts" / p))
mpl.rcParams.update({
    "font.family": "PT Serif", "font.size": 12,
    "axes.edgecolor": "#9AA0A6", "axes.linewidth": 1.0,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlecolor": "#1A1A1A",
    "axes.labelcolor": "#1A1A1A", "xtick.color": "#444", "ytick.color": "#444",
    "xtick.labelsize": 10.5, "ytick.labelsize": 10.5,
    "text.color": "#1A1A1A", "axes.grid": False,
})
INK = "#1A1A1A"; GREY = "#9AA0A6"
LGREY = "#EEF0F1"; LAMBER = "#FBEAD0"; LRED = "#F6E0DD"
COLORS = ["#2F6DA3", "#D98A12", "#2E7D5B", "#C0392B", "#7B5EA7",
          "#B0743A", "#4C9A9A", "#C05580", "#6B7F2A", "#5A6B7F"]

SIM_START = pd.Timestamp("2014-01-01")
FIT_END = pd.Timestamp("2021-12-31")
GATE_END = pd.Timestamp("2023-12-31")
TEST_START = pd.Timestamp("2024-01-01")


def book_equity(factor_wide: pd.DataFrame, panel: pd.DataFrame) -> pd.Series:
    bt = run_long_short(factor_wide, panel, basis="raw")
    net = fr.apply_frictions(bt.net_returns, bt.weights, panel)
    net = net[net.index >= SIM_START].fillna(0.0)
    return (1.0 + net).cumprod()


def rolling_icir_composite(wides: dict[str, pd.DataFrame], panel: pd.DataFrame) -> pd.DataFrame:
    """Точная копия ветки ic_blend_rolling из run_stage3._composite_on_panel."""
    ret = panel["ret"].unstack("secid")
    target = residualize_returns(ret, market_return(panel),
                                 window_bars=EVAL_PROTOCOL.beta_window_bars) \
        if market_clean_enabled() else ret
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)
    denom, out = None, None
    for _, F in wides.items():
        ics = ic_series(F, fwd, method="spearman").reindex(ret.index)
        mu = ics.rolling(250, min_periods=125).mean()
        sd = ics.rolling(250, min_periods=125).std()
        w = (mu / sd.replace(0.0, np.nan)).shift(skip)
        a = w.abs().fillna(0.0)
        denom = a if denom is None else denom + a
        term = _xs_zscore(F).mul(w.fillna(0.0), axis=0)
        out = term if out is None else out + term
    return out.div(denom.replace(0.0, np.nan), axis=0)


panel = load_panel("train_val_test", include_warmup=True)
print(f"panel {panel.index.get_level_values('begin').min():%Y-%m-%d} .. "
      f"{panel.index.get_level_values('begin').max():%Y-%m-%d}")

START_RUB = 1.0  # млн рублей

# ориентиры: IMOEX (ценовой индекс) и кэш под RUONIA (ACT/365)
imoex = panel["imoex"].groupby(level="begin").first().astype(float)
imoex = imoex[imoex.index >= SIM_START]
imoex_eq = imoex / imoex.iloc[0] * START_RUB
ruonia = panel["ruonia"].groupby(level="begin").first().astype(float)
ruonia = ruonia[ruonia.index >= SIM_START]
days = ruonia.index.to_series().diff().dt.days.fillna(1.0)
# колонка ruonia хранит ставку в процентах годовых (как в tz_sim: rate/100 * days/365)
ruonia_eq = (1.0 + ruonia / 100.0 * days / 365.0).cumprod() * START_RUB
print(f"IMOEX x{imoex_eq.iloc[-1]:.2f}, RUONIA x{ruonia_eq.iloc[-1]:.2f}")

ALL_SINGLES: dict[str, "pd.Series"] = {}
MIXES: dict[int, "pd.Series"] = {}
TSTAT: dict[str, float] = {}
WIDES_BY_EXP: dict[int, dict] = {}
LIB_LABEL: dict[str, tuple] = {}

for exp in (11, 12, 13):
    lib_dir = ROOT / f"experiments/exp_{exp}/champion/library"
    lib = json.loads((lib_dir / "library.json").read_text())
    wides, curves = {}, {}
    for row in lib["factors"]:
        fid = row["short_id"]
        code = (lib_dir / f"strategy_{fid}.py").read_text()
        ns: dict = {}
        exec(compile(code, "<factor>", "exec"), ns)  # noqa: S102
        F = ns["entrypoint"](panel)
        if isinstance(F, pd.Series):
            F = F.unstack("secid")
        F = F.astype(float)
        wides[fid] = F
        label = row["name"] if row["name"] != fid else fid
        curves[fid] = (label, book_equity(F, panel))
        print(f"exp_{exp} {fid}: final x{curves[fid][1].iloc[-1]:.2f}")
        prev = ALL_SINGLES.get(label)
        if prev is None or curves[fid][1].iloc[-1] > prev.iloc[-1]:
            ALL_SINGLES[label] = curves[fid][1]
            t = row["stage2"].get("ic_tstat_nw") or row["metrics"].get("ic_tstat") or 0.0
            TSTAT[label] = float(t)
            LIB_LABEL[label] = (exp, fid)
    comp = rolling_icir_composite(wides, panel)
    mix_eq = book_equity(comp, panel)
    print(f"exp_{exp} смесь: final x{mix_eq.iloc[-1]:.2f}")
    MIXES[exp] = mix_eq
    WIDES_BY_EXP[exp] = wides

    # полная книга симулятора: кэш под ставку + альфа; в линейном режиме не строится
    full_eq = None
    if not LINEAR:
        ch = ROOT / f"experiments/exp_{exp}/champion"
        res_d = pd.read_csv(ch / "daily_research[close].csv",
                            parse_dates=["date"]).set_index("date")["equity"]
        hold_d = pd.read_csv(ch / "daily_holdout[close].csv",
                             parse_dates=["date"]).set_index("date")["equity"]
        full_eq = pd.concat([res_d / res_d.iloc[0],
                             hold_d / hold_d.iloc[0] * (res_d.iloc[-1] / res_d.iloc[0])])
        print(f"exp_{exp} полная книга: final x{full_eq.iloc[-1]:.2f}")

    fig, ax = plt.subplots(figsize=(11.5, 6.4))
    fig.subplots_adjust(left=0.07, right=0.99, top=0.91,
                        bottom=0.31 if len(curves) > 6 else 0.26)
    ttl_mode = "линейная альфа long-short книги" if LINEAR else "портфель 1 млн рублей"
    ax.set_title(f"exp_{exp}: {ttl_mode} в каждом отобранном факторе "
                 f"и в их смеси против IMOEX и RUONIA, 2014–2026", loc="left")
    end = mix_eq.index.max()
    ax.axvspan(SIM_START, FIT_END, color=LGREY, zorder=0)
    ax.axvspan(FIT_END, GATE_END, color=LAMBER, alpha=0.55, zorder=0)
    ax.axvspan(TEST_START, end, color=LRED, alpha=0.6, zorder=0)
    for k, (fid, (label, eq)) in enumerate(
            sorted(curves.items(), key=lambda kv: -kv[1][1].iloc[-1])):
        ax.plot(eq.index, eq.values * START_RUB, lw=1.1,
                color=COLORS[k % len(COLORS)],
                label=f"{label} ({eq.iloc[-1]:.2f} млн)", alpha=0.9)
    ax.plot(mix_eq.index, mix_eq.values * START_RUB, lw=2.4, color=INK,
            label=f"смесь: чистая альфа без ставки ({mix_eq.iloc[-1]:.2f} млн)")
    if full_eq is not None:
        ax.plot(full_eq.index, full_eq.values * START_RUB, lw=2.6, color="#2E7D5B",
                label=f"полная книга: кэш под ставку + альфа ({full_eq.iloc[-1]:.2f} млн)")
    ax.plot(ruonia_eq.index, ruonia_eq.values, lw=1.7, color="#555555",
            ls=(0, (2, 2)), label=f"кэш под RUONIA ({ruonia_eq.iloc[-1]:.2f} млн)")
    ax.plot(imoex_eq.index, imoex_eq.values, lw=1.7, color="#8497AB",
            ls=(0, (6, 3)),
            label=f"IMOEX, ценовой индекс ({imoex_eq.iloc[-1]:.2f} млн)")
    ax.axvline(TEST_START, color="#C0392B", lw=1.2, ls=(0, (5, 3)))
    ymax = max(mix_eq.max(), (full_eq.max() if full_eq is not None else 0.0),
               ruonia_eq.max() / START_RUB, imoex_eq.max() / START_RUB,
               max(eq.max() for _, eq in curves.values()))
    for x0, x1, txt in [(SIM_START, FIT_END, "окно фитнеса 2014–2021"),
                        (FIT_END, GATE_END, "отбор\n2022–2023"),
                        (TEST_START, end, "тест 2024+\n(вскрыт однократно)")]:
        ax.text(x0 + (x1 - x0) / 2, ymax * 1.06, txt, ha="center", va="bottom",
                fontsize=9.6, color="#555")
    ax.set_yscale("log", base=2)
    ax.yaxis.set_major_formatter(
        mpl.ticker.FuncFormatter(lambda v, _: f"{v:g} млн"))
    ax.set_ylabel("стоимость портфеля, млн рублей (лог-шкала)")
    ax.set_ylim(top=ymax * 1.55)
    fig.legend(loc="lower center", fontsize=8.8, frameon=False, ncol=3,
               bbox_to_anchor=(0.52, 0.005))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    suffix = "_linear" if LINEAR else ""
    fig.savefig(HERE / f"fig_growth_exp{exp}{suffix}.pdf")
    if PREVIEW:
        fig.savefig(Path(PREVIEW) / f"fig_growth_exp{exp}{suffix}.png", dpi=110)
    plt.close(fig)
    print(f"saved fig_growth_exp{exp}{suffix}")

def _mix_from_wides(wides_dict):
    comp = rolling_icir_composite(wides_dict, panel)
    return book_equity(comp, panel)


if LINEAR:
    # смеси всех допущенных stage2 (без кластеризации); exp_11 совпадает со смесью
    # представителей (там допущенных ровно 6), поэтому считаем только 12 и 13
    ADMITTED_MIXES: dict[int, "pd.Series"] = {}
    for exp_id in (12, 13):
        adm = json.loads((ROOT / f"experiments/exp_{exp_id}/stage2_report.json")
                         .read_text())["admitted"]
        wides_all = dict(WIDES_BY_EXP[exp_id])
        for fid in adm:
            if fid in wides_all:
                continue
            fp = ROOT / f"experiments/exp_{exp_id}/all_elites/{fid}/strategy.py"
            if not fp.exists():
                continue
            ns2: dict = {}
            exec(compile(fp.read_text(), "<factor>", "exec"), ns2)  # noqa: S102
            F2 = ns2["entrypoint"](panel)
            wides_all[fid] = (F2.unstack("secid") if isinstance(F2, pd.Series) else F2).astype(float)
        ADMITTED_MIXES[exp_id] = _mix_from_wides(wides_all)
        print(f"exp_{exp_id} смесь всех допущенных ({len(wides_all)}): "
              f"final x{ADMITTED_MIXES[exp_id].iloc[-1]:.2f}")

    # объединённая смесь топ-10: общий пул библиотек, кластеризация 0.70 по корреляции
    # дневной альфы на окне отбора, представители по t-статистике
    sel_ret = pd.DataFrame({l: eq.pct_change() for l, eq in ALL_SINGLES.items()})
    sel_ret = sel_ret[(sel_ret.index >= "2022-01-01") & (sel_ret.index <= "2023-12-31")]
    corr_m = sel_ret.corr()
    reps_order, taken = [], set()
    for l in sorted(ALL_SINGLES, key=lambda k: -TSTAT.get(k, 0.0)):
        if l in taken:
            continue
        reps_order.append(l)
        for j in ALL_SINGLES:
            if j not in taken and corr_m.loc[l, j] >= 0.70:
                taken.add(j)
    top10_lbl = reps_order[:10]
    pooled_wides = {}
    for l in top10_lbl:
        exp_id, fid = LIB_LABEL[l]
        pooled_wides[l] = WIDES_BY_EXP[exp_id][fid]
    POOLED = _mix_from_wides(pooled_wides)
    print(f"объединённая смесь топ-10: final x{POOLED.iloc[-1]:.2f}")

    # exp_14: long-only книга 5% (линейна по построению: капитал либо в кэше, либо
    # в акциях; двойного счёта нет) — склейка champion research+holdout серий
    ch14 = ROOT / "experiments/exp_14/champion"
    _r = pd.read_csv(ch14 / "daily_research[close].csv",
                     parse_dates=["date"]).set_index("date")["equity"]
    _h = pd.read_csv(ch14 / "daily_holdout[close].csv",
                     parse_dates=["date"]).set_index("date")["equity"]
    BOOK14 = pd.concat([_r / _r.iloc[0], _h / _h.iloc[0] * (_r.iloc[-1] / _r.iloc[0])])
    print(f"exp_14 long-only книга: final x{BOOK14.iloc[-1]:.2f}")

    # сводный график: топ-3 одиночных фактора (по итоговому росту линейной альфы,
    # дубликаты сидов между библиотеками уже слиты по имени) и смеси трёх экспериментов
    top3 = sorted(ALL_SINGLES.items(), key=lambda kv: -kv[1].iloc[-1])[:3]
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    fig.subplots_adjust(left=0.07, right=0.99, top=0.90, bottom=0.24)
    ax.set_title("Линейная альфа: топ-3 одиночных фактора и смеси трёх экспериментов "
                 "против IMOEX и RUONIA, 2014–2026", loc="left")
    end = ruonia_eq.index.max()
    ax.axvspan(SIM_START, FIT_END, color=LGREY, zorder=0)
    ax.axvspan(FIT_END, GATE_END, color=LAMBER, alpha=0.55, zorder=0)
    ax.axvspan(TEST_START, end, color=LRED, alpha=0.6, zorder=0)
    for k, (label, eq) in enumerate(top3):
        ax.plot(eq.index, eq.values * START_RUB, lw=1.6, color=COLORS[k],
                label=f"фактор {label} ({eq.iloc[-1]:.2f} млн)")
    MIXC = {11: "#7B5EA7", 12: "#B0743A", 13: INK}
    for exp_id, eq in MIXES.items():
        ax.plot(eq.index, eq.values * START_RUB, lw=2.4, color=MIXC[exp_id],
                label=f"смесь exp_{exp_id} ({eq.iloc[-1]:.2f} млн)")
    for exp_id, eq in ADMITTED_MIXES.items():
        ax.plot(eq.index, eq.values * START_RUB, lw=2.0, color=MIXC[exp_id],
                ls=(0, (4, 2)),
                label=f"exp_{exp_id}: все допущенные ({eq.iloc[-1]:.2f} млн)")
    ax.plot(POOLED.index, POOLED.values * START_RUB, lw=2.0, color="#C0392B",
            label=f"объединённая топ-10 ({POOLED.iloc[-1]:.2f} млн)")
    ax.plot(BOOK14.index, BOOK14.values * START_RUB, lw=2.2, color="#2E7D5B",
            label=f"exp_14: long-only 5% книга ({BOOK14.iloc[-1]:.2f} млн)")
    ax.plot(ruonia_eq.index, ruonia_eq.values, lw=1.7, color="#555555",
            ls=(0, (2, 2)), label=f"RUONIA ({ruonia_eq.iloc[-1]:.2f} млн)")
    ax.plot(imoex_eq.index, imoex_eq.values, lw=1.7, color="#8497AB",
            ls=(0, (6, 3)), label=f"IMOEX ({imoex_eq.iloc[-1]:.2f} млн)")
    ax.axvline(TEST_START, color="#C0392B", lw=1.2, ls=(0, (5, 3)))
    ymax = max(ruonia_eq.max(), imoex_eq.max(),
               max(eq.max() for _, eq in top3),
               max(eq.max() for eq in MIXES.values()),
               max(eq.max() for eq in ADMITTED_MIXES.values()), POOLED.max(),
               BOOK14.max())
    for x0, x1, txt in [(SIM_START, FIT_END, "окно фитнеса 2014–2021"),
                        (FIT_END, GATE_END, "отбор\n2022–2023"),
                        (TEST_START, end, "тест 2024+\n(вскрыт однократно)")]:
        ax.text(x0 + (x1 - x0) / 2, ymax * 1.06, txt, ha="center", va="bottom",
                fontsize=9.6, color="#555")
    ax.set_yscale("log", base=2)
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:g} млн"))
    ax.set_ylabel("стоимость портфеля, млн рублей (лог-шкала)")
    ax.set_ylim(top=ymax * 1.55)
    fig.legend(loc="lower center", fontsize=8.4, frameon=False, ncol=3,
               bbox_to_anchor=(0.52, 0.005))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.savefig(HERE / "fig_linear_top3.pdf")
    if PREVIEW:
        fig.savefig(Path(PREVIEW) / "fig_linear_top3.png", dpi=110)
    plt.close(fig)
    print("saved fig_linear_top3")

    # таблица линейных метрик: research (до 2023) и тест (2024+)
    def _stats(eq):
        r = eq.pct_change().dropna()
        out = {}
        for tag, m in (("research", r.index <= "2023-12-31"), ("test", r.index >= "2024-01-01")):
            x = r[m]
            e = (1 + x).cumprod()
            yrs = max((x.index[-1] - x.index[0]).days / 365.25, 1e-9)
            mdd = float((1 - e / e.cummax()).max())
            cagr = float(e.iloc[-1] ** (1 / yrs) - 1)
            dn = x[x < 0]
            out[tag] = dict(pnl=float(e.iloc[-1] - 1), mdd=mdd,
                            calmar=cagr / mdd if mdd > 0 else float("nan"),
                            sharpe=float(x.mean() / x.std() * 252 ** 0.5),
                            sortino=float(x.mean() / dn.std() * 252 ** 0.5) if len(dn) > 2 else float("nan"))
        return out
    print("\n=== LINEAR ALPHA METRICS ===")
    rows = [(f"фактор {l}", eq) for l, eq in top3] + \
           [(f"смесь exp_{e}", eq) for e, eq in MIXES.items()] + \
           [(f"exp_{e}: все допущенные", eq) for e, eq in ADMITTED_MIXES.items()] + \
           [("объединённая топ-10", POOLED)] + \
           [("exp_14: long-only книга", BOOK14)] + \
           [("RUONIA", ruonia_eq / START_RUB), ("IMOEX", imoex_eq / START_RUB)]
    for name, eq in rows:
        st = _stats(eq)
        print(f"{name:26s} research: pnl={st['research']['pnl']:+.1%} calmar={st['research']['calmar']:+.2f} "
              f"mdd={st['research']['mdd']:.1%} sharpe={st['research']['sharpe']:+.2f} sortino={st['research']['sortino']:+.2f} | "
              f"test: pnl={st['test']['pnl']:+.1%} calmar={st['test']['calmar']:+.2f} mdd={st['test']['mdd']:.1%} "
              f"sharpe={st['test']['sharpe']:+.2f} sortino={st['test']['sortino']:+.2f}")

print("results figs done")
