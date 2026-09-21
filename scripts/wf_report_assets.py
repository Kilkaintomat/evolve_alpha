#!/usr/bin/env python
"""Графики и ряды для раздела walk-forward: сравнение с единым окном и двух схем.

Читает выход scripts/cutout_wf_rankers.py (cutout_wf/holes_<lib>, cutout_wf/continuous_strong)
и ряды книги B2 из стадии 3 (stage3/<lib>__<arm>/daily_research[B2].csv).

Пишет три вещи на каждый эксперимент:

  cutout_wf/single_window_<lib>/glued_<arm>.csv   ряд единого окна, обрезанный по барам дыр;
                                                  формат совпадает с glued_<arm>.csv ранкеров,
                                                  поэтому обзорный сайт подхватывает его тем
                                                  же правилом cutout_wf*/**/glued_*.csv
  cutout_wf/wf_vs_single_window.png               Sharpe и PnL: walk-forward против единого окна
  cutout_wf/wf_holes_vs_continuous.png            две схемы на strong плюс доля пропущенных блоков

Единое окно — комбайнер зафиксирован одним аргмаксимумом на 2023-2024 и не переобучается;
walk-forward — комбайнер переобучается перед каждой дырой. Бары, книга и комиссия одни и те
же, поэтому разница между столбиками это цена переобучения, а не разных условий.

    PYTHONPATH=src .venv/bin/python scripts/wf_report_assets.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundation.annualization import ANNUAL_BARS  # noqa: E402
from foundation.scoring import calmar_from_path  # noqa: E402

EXPS = (909, 910)
LIBS = {"strong": "strong", "ensemble": "medium", "ensemble_nobh": "base"}
ARMS = ("equal_rank", "ic_blend")


def hole_windows(exp: int) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    meta = json.loads((ROOT / f"experiments/exp_{exp}/run_meta.json").read_text())
    return [(pd.Timestamp(a), pd.Timestamp(b))
            for a, b in meta["fit_exclude"]["windows"]]


def card(net: pd.Series) -> dict:
    """Те же величины, что пишет cutout_wf_rankers в glued: иначе столбики несравнимы."""
    eq = (1.0 + net).cumprod().to_numpy()
    sd = float(net.std(ddof=1))
    peak = np.maximum.accumulate(np.concatenate([[1.0], eq]))[1:]
    return {"n_days": len(net), "net_pnl": float(eq[-1] - 1.0),
            "calmar": float(calmar_from_path(eq)),
            "sharpe": float(net.mean() / sd * np.sqrt(ANNUAL_BARS)) if sd > 1e-12 else float("nan"),
            "max_drawdown": float((1.0 - eq / peak).max())}


def single_window_series(exp: int, lib: str, arm: str,
                         windows: list[tuple[pd.Timestamp, pd.Timestamp]]) -> pd.Series:
    path = ROOT / f"experiments/exp_{exp}/stage3/{lib}__{arm}/daily_research[B2].csv"
    net = pd.read_csv(path, index_col=0, parse_dates=True)["net"].astype(float)
    parts = [net.loc[lo:hi] for lo, hi in windows]
    return pd.concat([p for p in parts if len(p)]).sort_index()


def write_single_window(exp: int, windows) -> dict[tuple[str, str], dict]:
    out: dict[tuple[str, str], dict] = {}
    for lib in LIBS:
        d = ROOT / f"experiments/exp_{exp}/cutout_wf/single_window_{lib}"
        d.mkdir(parents=True, exist_ok=True)
        (d / "README.md").write_text(
            "Ряд единого окна, обрезанный по барам дыр. Не выход ранкеров: комбайнер здесь\n"
            "зафиксирован одним аргмаксимумом стадии 3 и не переобучается. Лежит рядом ради\n"
            "того, чтобы обзорный сайт рисовал обе кривые на одной оси.\n"
            "Построен scripts/wf_report_assets.py из stage3/<lib>__<arm>/daily_research[B2].csv.\n")
        for arm in ARMS:
            net = single_window_series(exp, lib, arm, windows)
            eq = (1.0 + net).cumprod()
            frame = pd.DataFrame({"equity": eq, "net": net})
            frame.index.name = "begin"
            frame.to_csv(d / f"glued_{arm}.csv")
            out[(lib, arm)] = card(net)
    return out


def wf_cards(exp: int, sub: str) -> dict[str, dict]:
    m = json.loads((ROOT / f"experiments/exp_{exp}/cutout_wf/{sub}/metrics.json").read_text())
    return {arm: m["results"][arm]["glued"] for arm in ARMS if arm in m["results"]}


def skipped_blocks(exp: int, sub: str, arm: str = "equal_rank") -> tuple[int, int]:
    j = json.loads((ROOT / f"experiments/exp_{exp}/cutout_wf/{sub}/journal_{arm}.json").read_text())
    return sum(1 for r in j if "skipped" in r), len(j)


def plot_vs_single(exp: int, single: dict, out: Path) -> None:
    labels, wf_s, sw_s, wf_p, sw_p = [], [], [], [], []
    for lib, label in LIBS.items():
        cards = wf_cards(exp, f"holes_{lib}")
        for arm in ARMS:
            labels.append(f"{label}\n{arm}")
            wf_s.append(cards[arm]["sharpe"])
            sw_s.append(single[(lib, arm)]["sharpe"])
            wf_p.append(cards[arm]["net_pnl"] * 100)
            sw_p.append(single[(lib, arm)]["net_pnl"] * 100)

    x = np.arange(len(labels))
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True)
    for ax, (a, b, name) in zip(axes, [(wf_s, sw_s, "Sharpe"), (wf_p, sw_p, "PnL за весь вырез, %")]):
        ax.bar(x - 0.2, a, 0.4, label="walk-forward (holes)", color="tab:blue")
        ax.bar(x + 0.2, b, 0.4, label="единое окно", color="tab:orange", alpha=0.85)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_ylabel(name)
        ax.grid(alpha=0.3, axis="y")
    axes[0].set_title(f"exp_{exp}: walk-forward против единого окна на одних барах дыр\n"
                      f"книга B2 top_k=10 / n_drop=1, комиссия 3 бп за сторону", fontsize=11)
    axes[0].legend(loc="best", fontsize=9)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "wf_vs_single_window.png", dpi=130)
    plt.close(fig)


def plot_schemes(exp: int, out: Path) -> None:
    schemes = {"holes": "holes_strong", "continuous": "continuous_strong"}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))

    for name, sub in schemes.items():
        df = pd.read_csv(ROOT / f"experiments/exp_{exp}/cutout_wf/{sub}/glued_equal_rank.csv")
        axes[0].plot(range(len(df)), df["equity"], lw=1.6, label=name)
    axes[0].axhline(1.0, color="grey", lw=0.8, ls="--")
    axes[0].set_title(f"exp_{exp} strong / equal_rank: капитал на складке дыр")
    axes[0].set_xlabel("бар внутри склейки дыр")
    axes[0].set_ylabel("капитал")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    names, done, skip = [], [], []
    for name, sub in schemes.items():
        s, total = skipped_blocks(exp, sub)
        names.append(name)
        done.append(total - s)
        skip.append(s)
    axes[1].bar(names, done, 0.5, label="блоки прочитаны", color="tab:green", alpha=0.8)
    axes[1].bar(names, skip, 0.5, bottom=done, label="блоки пропущены", color="tab:red", alpha=0.8)
    for i, (d, s) in enumerate(zip(done, skip)):
        axes[1].text(i, d + s + 0.3, f"{s} из {d + s}", ha="center", fontsize=9)
    axes[1].set_ylabel("блоков walk-forward")
    axes[1].set_title("сколько выреза схема реально читает")
    axes[1].legend(fontsize=9)
    axes[1].grid(alpha=0.3, axis="y")

    fig.tight_layout()
    fig.savefig(out / "wf_holes_vs_continuous.png", dpi=130)
    plt.close(fig)


def main() -> int:
    for exp in EXPS:
        out = ROOT / f"experiments/exp_{exp}/cutout_wf"
        out.mkdir(parents=True, exist_ok=True)
        windows = hole_windows(exp)
        single = write_single_window(exp, windows)
        plot_vs_single(exp, single, out)
        plot_schemes(exp, out)
        print(f"exp_{exp}: ряды единого окна + wf_vs_single_window.png + "
              f"wf_holes_vs_continuous.png -> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
