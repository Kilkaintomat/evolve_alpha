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
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel                      # noqa: E402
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

for exp in (11, 12):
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
    comp = rolling_icir_composite(wides, panel)
    mix_eq = book_equity(comp, panel)
    print(f"exp_{exp} смесь: final x{mix_eq.iloc[-1]:.2f}")

    # полная книга симулятора: кэш под ставку + альфа; склейка research (2014–2023)
    # и holdout (2024+) дневных серий champion (обе в текущей конвенции фондирования)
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
    ax.set_title(f"exp_{exp}: портфель 1 млн рублей в каждом отобранном факторе "
                 f"и в их смеси против IMOEX и кэша, 2014–2026", loc="left")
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
    ax.plot(full_eq.index, full_eq.values * START_RUB, lw=2.6, color="#2E7D5B",
            label=f"полная книга: кэш под ставку + альфа ({full_eq.iloc[-1]:.2f} млн)")
    ax.plot(ruonia_eq.index, ruonia_eq.values, lw=1.7, color="#555555",
            ls=(0, (2, 2)), label=f"кэш под RUONIA ({ruonia_eq.iloc[-1]:.2f} млн)")
    ax.plot(imoex_eq.index, imoex_eq.values, lw=1.7, color="#8497AB",
            ls=(0, (6, 3)),
            label=f"IMOEX, ценовой индекс ({imoex_eq.iloc[-1]:.2f} млн)")
    ax.axvline(TEST_START, color="#C0392B", lw=1.2, ls=(0, (5, 3)))
    ymax = max(mix_eq.max(), full_eq.max(), ruonia_eq.max() / START_RUB,
               imoex_eq.max() / START_RUB,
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
    fig.savefig(HERE / f"fig_growth_exp{exp}.pdf")
    if PREVIEW:
        fig.savefig(Path(PREVIEW) / f"fig_growth_exp{exp}.png", dpi=110)
    plt.close(fig)
    print(f"saved fig_growth_exp{exp}")

print("results figs done")
