#!/usr/bin/env python
"""Отчёт exp31_score_smoothing: сглаженные руки против контроля span=1 и якоря.

Входы (ТОЛЬКО чтение):
  experiments/holdout26_combiners/exp31_score_smoothing/{base,strong}/   варианты
  experiments/holdout26_combiners/b2_k3n2{,_strong}/                     якорь Яны

Что делает отчёт:
  * metrics.csv: набор x окно x вариант x контур издержек (net / net_honest /
    net_ruonia) x метрики, плюс якорь equal_rank_fit и бенчмарки;
  * paired_bootstrap.csv: парный moving-block bootstrap разностей ДНЕВНЫХ чистых
    доходностей (блок 21, 5000 выборок, сид фиксирован). Из одних и тех же 5000
    перевыборок берутся обе пары квантилей: 90% (вторичные) и 95% (со-первичные,
    поправка Бонферрони на семью из двух реализаций). Даты — inner join, n_days
    явно, пропуски нулями не заполняются;
  * success_rule.json: правило успеха раздела 9 протокола, оба со-первичных исхода;
  * summary.md: оборот до/после, три контура рядом, обязательные оговорки
    разделов 2 и 6.2, парные сравнения, вердикт;
  * figs/: оборот и чистая доходность как функция span (описательно), капитал и
    накопленная разность первичного сравнения.

Запуск: PYTHONPATH=src .venv/bin/python scripts/exp31_score_smoothing_report.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundation.scoring import calmar_from_path  # noqa: E402
from factor_portfolio.score_smoothing import SPAN_LADDER  # noqa: E402

COMB_ROOT = ROOT / "experiments" / "holdout26_combiners"
PRESENTATION_ID = "exp31_score_smoothing"
STATIC_DIRS = {"base": COMB_ROOT / "b2_k3n2", "strong": COMB_ROOT / "b2_k3n2_strong"}
EXP30_DIR = COMB_ROOT / "exp30_extended_rankers"
LIBRARIES = ("base", "strong")
ARMS = ("equal_rank_wf", "ic_blend_wf", "catboost_yetirank_wf",
        "dual_catboost_yetirank_wf")
IMPLS = ("ema_raw", "ema_rank")
ANCHOR = "equal_rank_fit"
PRIMARY_ARM = "dual_catboost_yetirank_wf"

# w2025only — описательное окно, добавлено 2026-08-21 после прочтения результатов
# (docs/protocol/exp31_score_smoothing_addendum_w2025.md). Вместе с w202601 даёт два
# НЕПЕРЕСЕКАЮЩИХСЯ куска отложенного периода; три окна 2025+ вложены друг в друга.
WINDOWS = {"fit": "2014–2022",
           "val": "2023–2024",
           "w2025only": "2025 год",
           "w202501": "январь 2025 – июль 2026",
           "w202601": "январь – июль 2026",
           "w202603": "март – июль 2026"}
RETROSPECTIVE_WINDOWS = ("w2025only", "w202501", "w202601", "w202603")
CONTOURS = ("net", "net_honest", "net_ruonia")
METRICS = ("net_pnl", "cagr", "sharpe", "sortino", "calmar", "max_drawdown",
           "turnover_ann", "ulcer", "martin", "ruonia_cagr")

# статистика — те же константы, что в scripts/exp30_extended_rankers_report.py
BLOCK_LEN = 21
N_BOOT = 5000
BOOTSTRAP_SEED = 20260820
CI = 0.90                  # вторичные сравнения
CI_PRIMARY = 0.95          # со-первичные: Бонферрони на семью из двух реализаций

# правило успеха раздела 9 протокола
TURNOVER_MAX_RATIO = 0.60  # оборот сглаженной <= 0.60 x несглаженной
MDD_TOLERANCE = 0.0        # просадка не хуже, допуск 0.0 п.п.

PRIMARY = {"library": "strong", "window": "w202501", "arm": PRIMARY_ARM,
           "contour": "net"}

INK = "#20242B"
MUT = "#6A7280"
GRID = "#E3E6EA"
ARM_COLORS = {
    "equal_rank_wf": "#8A8983",
    "ic_blend_wf": "#4E8FC7",
    "catboost_yetirank_wf": "#D65F32",
    "dual_catboost_yetirank_wf": "#2B8C6B",
}

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "pdf.fonttype": 42,
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": MUT, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": MUT, "ytick.color": MUT,
    "text.color": INK, "axes.labelcolor": INK,
    "grid.color": GRID, "grid.linewidth": 0.6,
})


def variant_name(arm: str, impl: str, span: int) -> str:
    return f"{arm}__{impl}_s{span:03d}"


# ---------------------------------------------------------------------------
# Загрузка (только чтение)
# ---------------------------------------------------------------------------

def load_variants(out_root: Path) -> dict[str, dict[str, dict]]:
    """{library: {variant_name: payload}} из <variant>.json обоих наборов."""
    out: dict[str, dict[str, dict]] = {}
    for library in LIBRARIES:
        lib_dir = out_root / library
        rows: dict[str, dict] = {}
        for path in sorted(lib_dir.glob("*__*_s*.json")):
            payload = json.loads(path.read_text())
            rows[payload["variant"]] = payload
        out[library] = rows
    return out


def primary_span(variants: dict, library: str, arm: str, impl: str) -> int | None:
    """S* пары: единственный вариант с ролью primary."""
    spans = [p["span"] for p in variants[library].values()
             if p["arm"] == arm and p["impl"] == impl and "primary" in p["roles"]]
    if len(spans) != 1:
        return None
    return int(spans[0])


def selection_of(variants: dict, library: str, arm: str, impl: str) -> dict | None:
    for payload in variants[library].values():
        if payload["arm"] == arm and payload["impl"] == impl:
            return payload["selection"]
    return None


class DailyCache:
    """Дневные ряды net: варианты exp31 и якорь Яны, без пересчёта."""

    def __init__(self, out_root: Path):
        self.out_root = out_root
        self._cache: dict[tuple[str, str, str], pd.Series | None] = {}

    def net(self, library: str, name: str, win: str) -> pd.Series | None:
        key = (library, name, win)
        if key not in self._cache:
            if name == ANCHOR:
                path = STATIC_DIRS[library] / f"daily_{ANCHOR}_{win}.csv"
            else:
                path = self.out_root / library / f"daily_{name}_{win}.csv"
            if not path.is_file():
                self._cache[key] = None
            else:
                frame = pd.read_csv(path, index_col=0, parse_dates=True,
                                    float_precision="round_trip")
                self._cache[key] = frame["net"].rename(name)
        return self._cache[key]


# ---------------------------------------------------------------------------
# metrics.csv
# ---------------------------------------------------------------------------

def bench_metrics(path: pd.Series) -> dict:
    arr = path.dropna().to_numpy(dtype=float)
    ret = pd.Series(arr).pct_change().dropna().to_numpy(dtype=float)
    n = max(len(arr), 1)
    dd = 1.0 - arr / np.maximum.accumulate(arr)
    sd = ret.std(ddof=1) if len(ret) > 2 else 0.0
    downside = ret[ret < 0]
    sdn = downside.std(ddof=1) if len(downside) > 2 else 0.0
    return {
        "net_pnl": float(arr[-1] - 1.0),
        "cagr": float(arr[-1] ** (252.0 / n) - 1.0),
        "sharpe": float(ret.mean() / sd * np.sqrt(252)) if sd > 1e-14 else float("nan"),
        "sortino": (float(ret.mean() / sdn * np.sqrt(252)) if sdn > 1e-14
                    else float("nan")),
        "calmar": float(calmar_from_path(arr)),
        "max_drawdown": float(dd.max()) if len(arr) else float("nan"),
        "turnover_ann": float("nan"),
    }


def metrics_table(out_root: Path, variants: dict) -> pd.DataFrame:
    recs: list[dict] = []
    for library in LIBRARIES:
        for name, payload in variants[library].items():
            for win, card in payload["windows"].items():
                if win not in WINDOWS:
                    continue
                for contour in CONTOURS:
                    row = card["contours"][contour]
                    recs.append({
                        "library": library, "window": win, "arm": payload["arm"],
                        "impl": payload["impl"], "span": payload["span"],
                        "roles": "+".join(payload["roles"]), "variant": name,
                        "contour": contour, "source": "exp31",
                        "start": card["start"], "stop": card["stop"],
                        "n_days": card["n_days"],
                        **{m: row.get(m) for m in METRICS},
                        "retrospective": win in RETROSPECTIVE_WINDOWS,
                    })
        anchor_path = STATIC_DIRS[library] / f"{ANCHOR}__b2k3n2.json"
        if anchor_path.is_file():
            anchor_card = json.loads(anchor_path.read_text())
            for win, card in anchor_card["windows"].items():
                if win not in WINDOWS:
                    continue
                recs.append({
                    "library": library, "window": win, "arm": ANCHOR,
                    "impl": "-", "span": None, "roles": "anchor",
                    "variant": ANCHOR, "contour": "net", "source": "anchor",
                    "start": card.get("start"), "stop": card.get("stop"),
                    "n_days": card.get("n_days"),
                    **{m: card.get(m) for m in METRICS},
                    "retrospective": win in RETROSPECTIVE_WINDOWS,
                })
        for win in WINDOWS:
            bench_path = out_root / library / f"benchmarks_{win}.csv"
            if not bench_path.is_file():
                continue
            bench = pd.read_csv(bench_path, index_col=0, parse_dates=True)
            for col, label in (("mcftrr_ret", "MCFTRR"), ("imoex_ret", "IMOEX"),
                               ("ruonia_ret", "RUONIA")):
                path = (1 + bench[col].fillna(0)).cumprod()
                recs.append({
                    "library": library, "window": win, "arm": label,
                    "impl": "-", "span": None, "roles": "benchmark",
                    "variant": label, "contour": "net", "source": "benchmark",
                    "start": str(path.index[0].date()),
                    "stop": str(path.index[-1].date()), "n_days": len(path),
                    **bench_metrics(path),
                    "retrospective": win in RETROSPECTIVE_WINDOWS,
                })
    frame = pd.DataFrame(recs)
    if frame.empty:
        return frame
    order = {w: i for i, w in enumerate(WINDOWS)}
    return frame.sort_values(
        ["library", "window", "arm", "impl", "span", "contour"],
        key=lambda s: s.map(order) if s.name == "window" else s).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Парный moving-block bootstrap: обе пары квантилей из одних перевыборок
# ---------------------------------------------------------------------------

def moving_block_bootstrap(diff: np.ndarray, *, block: int = BLOCK_LEN,
                           n_boot: int = N_BOOT,
                           seed: int = BOOTSTRAP_SEED) -> dict:
    """CI среднего разности; из одних 5000 перевыборок — квантили 90% и 95%."""
    n = len(diff)
    if n < 2:
        nan = float("nan")
        return {"mean": nan, "ci90_low": nan, "ci90_high": nan,
                "ci95_low": nan, "ci95_high": nan, "p_le_zero": nan,
                "n_blocks": 0, "block_len": 0}
    block = min(block, n)
    n_blocks = int(np.ceil(n / block))
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n - block + 1, size=(n_boot, n_blocks))
    offsets = np.arange(block)
    idx = (starts[:, :, None] + offsets[None, None, :]).reshape(n_boot, -1)[:, :n]
    means = diff[idx].mean(axis=1)
    lo90, hi90 = np.quantile(means, [(1 - CI) / 2, 1 - (1 - CI) / 2])
    lo95, hi95 = np.quantile(means, [(1 - CI_PRIMARY) / 2, 1 - (1 - CI_PRIMARY) / 2])
    return {"mean": float(diff.mean()),
            "ci90_low": float(lo90), "ci90_high": float(hi90),
            "ci95_low": float(lo95), "ci95_high": float(hi95),
            "p_le_zero": float(np.mean(means <= 0.0)),
            "n_blocks": n_blocks, "block_len": block}


def span1_control(arm: str) -> str:
    """Канонический контроль <arm>@span1 раздела 4 протокола: книга, побитово
    совпадающая с exp30_extended_rankers. Это книга СЫРОГО скора (ema_raw@1);
    ema_rank@1 у dual-руки с ней расходится на редких барах конфликта голов —
    задокументированная находка теста 1, а не второй контроль."""
    return variant_name(arm, "ema_raw", 1)


def comparison_plan(variants: dict, library: str) -> list[tuple[str, str, str]]:
    """(вариант, референс, вид) по разделу 8 протокола; референс — имя файла
    дневного ряда (вариант exp31 или equal_rank_fit)."""
    plan: list[tuple[str, str, str]] = []
    for impl in IMPLS:
        star = {arm: primary_span(variants, library, arm, impl) for arm in ARMS}
        if any(s is None for s in star.values()):
            continue
        plan.append((variant_name(PRIMARY_ARM, impl, star[PRIMARY_ARM]),
                     span1_control(PRIMARY_ARM), "primary_family"))
        plan.append((variant_name(PRIMARY_ARM, impl, star[PRIMARY_ARM]),
                     ANCHOR, "dual_vs_anchor"))
        plan.append((variant_name("catboost_yetirank_wf", impl,
                                  star["catboost_yetirank_wf"]),
                     span1_control("catboost_yetirank_wf"),
                     "single_vs_unsmoothed"))
        plan.append((variant_name("equal_rank_wf", impl, star["equal_rank_wf"]),
                     ANCHOR, "equal_rank_vs_anchor"))
        plan.append((variant_name("ic_blend_wf", impl, star["ic_blend_wf"]),
                     span1_control("ic_blend_wf"), "ic_blend_vs_unsmoothed"))
    for arm in ARMS:
        s_raw = primary_span(variants, library, arm, "ema_raw")
        s_rank = primary_span(variants, library, arm, "ema_rank")
        if s_raw is not None and s_rank is not None:
            plan.append((variant_name(arm, "ema_raw", s_raw),
                         variant_name(arm, "ema_rank", s_rank), "raw_vs_rank"))
    # размер находки теста 1: книга ema_rank@1 против канонического контроля
    plan.append((variant_name(PRIMARY_ARM, "ema_rank", 1),
                 span1_control(PRIMARY_ARM), "span1_parity_finding"))
    return plan


def paired_table(out_root: Path, variants: dict, daily: DailyCache) -> pd.DataFrame:
    recs: list[dict] = []
    for library in LIBRARIES:
        for name_a, name_b, kind in comparison_plan(variants, library):
            payload_a = variants[library].get(name_a)
            impl = payload_a["impl"] if payload_a else "-"
            for win in WINDOWS:
                a = daily.net(library, name_a, win)
                b = daily.net(library, name_b, win)
                if a is None or b is None:
                    continue
                # inner join по датам, без заполнения пропусков нулями
                joined = pd.concat([a, b], axis=1, join="inner").dropna()
                if joined.empty:
                    continue
                diff = (joined.iloc[:, 0] - joined.iloc[:, 1]).to_numpy(dtype=float)
                boot = moving_block_bootstrap(diff)
                recs.append({
                    "library": library, "window": win, "kind": kind,
                    "arm": name_a, "reference": name_b, "impl": impl,
                    "n_days": int(len(diff)),
                    "n_days_arm": int(len(a)), "n_days_reference": int(len(b)),
                    "start": str(joined.index[0].date()),
                    "stop": str(joined.index[-1].date()),
                    "mean_daily_diff": boot["mean"],
                    "ci90_low": boot["ci90_low"], "ci90_high": boot["ci90_high"],
                    "ci95_low": boot["ci95_low"], "ci95_high": boot["ci95_high"],
                    "p_le_zero": boot["p_le_zero"],
                    "block_len": boot["block_len"], "n_blocks": boot["n_blocks"],
                    "n_boot": N_BOOT, "seed": BOOTSTRAP_SEED,
                    "primary": bool(kind == "primary_family"
                                    and library == PRIMARY["library"]
                                    and win == PRIMARY["window"]),
                    "retrospective": win in RETROSPECTIVE_WINDOWS,
                })
    return pd.DataFrame(recs)


# ---------------------------------------------------------------------------
# Правило успеха (раздел 9 протокола): оба со-первичных исхода
# ---------------------------------------------------------------------------

def success_rule(variants: dict, paired: pd.DataFrame) -> dict:
    def _card(library: str, name: str, win: str) -> dict | None:
        payload = variants[library].get(name)
        if payload is None or win not in payload["windows"]:
            return None
        return payload["windows"][win]["contours"][PRIMARY["contour"]]

    out: dict = {
        "primary": {**PRIMARY,
                    "reference": "канонический контроль <arm>@span1 раздела 4 "
                                 "(книга сырого скора, побитово = exp30)",
                    "co_primary_impls": list(IMPLS)},
        "bootstrap": {"block_len": BLOCK_LEN, "n_boot": N_BOOT,
                      "seed": BOOTSTRAP_SEED, "ci_secondary": CI,
                      "ci_primary": CI_PRIMARY,
                      "note": "95% — поправка Бонферрони на семью из двух "
                              "со-первичных реализаций при семейном уровне 90%"},
        "thresholds": {"turnover_max_ratio": TURNOVER_MAX_RATIO,
                       "mdd_tolerance_pp": MDD_TOLERANCE},
        "span_target_unreached": {},
        "per_impl": {},
    }
    for library in LIBRARIES:
        for arm in ARMS:
            for impl in IMPLS:
                sel = selection_of(variants, library, arm, impl)
                if sel is not None and not sel["reached"]:
                    out["span_target_unreached"][f"{library}/{arm}/{impl}"] = True

    verdicts: dict[str, bool] = {}
    for impl in IMPLS:
        star = primary_span(variants, PRIMARY["library"], PRIMARY_ARM, impl)
        entry: dict = {"impl": impl, "span": star}
        if star is None:
            entry["error"] = "нет первичного варианта"
            out["per_impl"][impl] = entry
            verdicts[impl] = False
            continue
        name_s = variant_name(PRIMARY_ARM, impl, star)
        name_1 = span1_control(PRIMARY_ARM)
        sel = selection_of(variants, PRIMARY["library"], PRIMARY_ARM, impl) or {}
        entry["alpha"] = sel.get("alpha")
        entry["span_target_unreached"] = not sel.get("reached", True)

        row = paired[(paired.library == PRIMARY["library"])
                     & (paired.window == PRIMARY["window"])
                     & (paired.arm == name_s) & (paired.reference == name_1)]
        base_star = primary_span(variants, "base", PRIMARY_ARM, impl)
        base_row = (paired[(paired.library == "base")
                           & (paired.window == PRIMARY["window"])
                           & (paired.arm == variant_name(PRIMARY_ARM, impl,
                                                         base_star))
                           & (paired.reference == name_1)]
                    if base_star is not None else paired.iloc[0:0])
        card_s = _card(PRIMARY["library"], name_s, PRIMARY["window"])
        card_1 = _card(PRIMARY["library"], name_1, PRIMARY["window"])
        if row.empty or card_s is None or card_1 is None:
            entry["error"] = "нет данных первичного сравнения"
            out["per_impl"][impl] = entry
            verdicts[impl] = False
            continue
        row = row.iloc[0]
        base_mean = (float(base_row.iloc[0]["mean_daily_diff"])
                     if not base_row.empty else float("nan"))
        checks = {
            "mean_daily_diff>0": bool(row["mean_daily_diff"] > 0),
            "ci95_low>0": bool(row["ci95_low"] > 0),
            "turnover<=0.60x_unsmoothed": bool(
                card_s["turnover_ann"]
                <= TURNOVER_MAX_RATIO * card_1["turnover_ann"]),
            "mdd<=unsmoothed+0.0pp": bool(
                card_s["max_drawdown"] <= card_1["max_drawdown"] + MDD_TOLERANCE),
            "base_sign>0": bool(np.isfinite(base_mean) and base_mean > 0),
        }
        entry["checks"] = checks
        entry["values"] = {
            "mean_daily_diff": float(row["mean_daily_diff"]),
            "ci90_low": float(row["ci90_low"]), "ci90_high": float(row["ci90_high"]),
            "ci95_low": float(row["ci95_low"]), "ci95_high": float(row["ci95_high"]),
            "p_le_zero": float(row["p_le_zero"]), "n_days": int(row["n_days"]),
            "turnover_smoothed": card_s["turnover_ann"],
            "turnover_unsmoothed": card_1["turnover_ann"],
            "turnover_ratio": card_s["turnover_ann"] / card_1["turnover_ann"],
            "max_drawdown_smoothed": card_s["max_drawdown"],
            "max_drawdown_unsmoothed": card_1["max_drawdown"],
            "base_mean_daily_diff": base_mean,
            "base_span": base_star,
        }
        entry["passed"] = bool(all(checks.values()))
        out["per_impl"][impl] = entry
        verdicts[impl] = entry["passed"]

    passed = [impl for impl, ok in verdicts.items() if ok]
    out["verdict"] = (f"успех: правило выполнено для {', '.join(passed)}"
                      if passed else "гипотеза не подтверждена")
    out["passed_impls"] = passed
    return out


# ---------------------------------------------------------------------------
# Фигуры
# ---------------------------------------------------------------------------

def _plot_span_curves(out_root: Path, variants: dict, sel_frame: pd.DataFrame,
                      figs: Path) -> None:
    """Оборот (fit, все пробы правила) и чистая доходность (по вариантам) как
    функция span. Описательная фигура, не основание выбора."""
    for library in LIBRARIES:
        for impl in IMPLS:
            fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.6))
            ax_t, ax_p = axes
            for arm in ARMS:
                sub = sel_frame[(sel_frame.library == library)
                                & (sel_frame.arm == arm)
                                & (sel_frame.impl == impl)]
                if sub.empty:
                    continue
                sub = sub.sort_values("probe_span")
                color = ARM_COLORS.get(arm, MUT)
                star = int(sub["span"].iloc[0])
                ax_t.plot(sub["probe_span"], sub["probe_turnover"], color=color,
                          lw=1.2, marker="o", ms=2.5, label=f"{arm} (S*={star})")
                ax_t.axvline(star, color=color, lw=0.6, ls=":", alpha=0.6)
                spans, pnls = [], []
                for payload in variants[library].values():
                    if payload["arm"] != arm or payload["impl"] != impl:
                        continue
                    card = payload["windows"].get("w202501")
                    if card is None:
                        continue
                    spans.append(payload["span"])
                    pnls.append(card["contours"]["net"]["net_pnl"])
                if spans:
                    order = np.argsort(spans)
                    ax_p.plot(np.asarray(spans)[order], np.asarray(pnls)[order],
                              color=color, lw=1.2, marker="o", ms=3,
                              label=f"{arm}")
            target = sel_frame[(sel_frame.library == library)
                               & (sel_frame.impl == impl)]["target"]
            if not target.empty:
                ax_t.axhline(float(target.iloc[0]), color=INK, lw=1.0, ls="--",
                             label=f"цель {ANCHOR} = {float(target.iloc[0]):.1f}")
            ax_t.set_xscale("log")
            ax_t.set_xlabel("span (лог)")
            ax_t.set_ylabel("turnover_ann на fit")
            ax_t.set_title(f"{library}/{impl}: оборот книги как функция span "
                           "(входы правила 6.1)", fontsize=9, loc="left")
            ax_t.grid(alpha=0.7)
            ax_t.legend(frameon=False, fontsize=6.5)
            ax_p.set_xscale("log")
            ax_p.set_xlabel("span (лог)")
            ax_p.set_ylabel("net_pnl на w202501")
            ax_p.axhline(0.0, color=MUT, lw=0.7)
            ax_p.set_title("чистая доходность как функция span (описательно, "
                           "ретроспективное окно)", fontsize=9, loc="left")
            ax_p.grid(alpha=0.7)
            ax_p.legend(frameon=False, fontsize=6.5)
            for ext in ("pdf", "png"):
                fig.savefig(figs / f"fig_span_curve_{library}_{impl}.{ext}")
            plt.close(fig)
            print(f"wrote fig_span_curve_{library}_{impl}.pdf|png")


def _plot_primary(out_root: Path, variants: dict, daily: DailyCache,
                  figs: Path) -> None:
    """Капитал и накопленная разность первичного сравнения (strong, w202501)."""
    library, win = PRIMARY["library"], PRIMARY["window"]
    for impl in IMPLS:
        star = primary_span(variants, library, PRIMARY_ARM, impl)
        if star is None:
            continue
        name_s = variant_name(PRIMARY_ARM, impl, star)
        name_1 = span1_control(PRIMARY_ARM)
        rows = {name_1: ("#B4622B", f"span=1 (контроль)"),
                name_s: ("#2B8C6B", f"span={star} (S*)"),
                ANCHOR: (INK, "equal_rank_fit (якорь)")}
        fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.6))
        ax_e, ax_d = axes
        base_net = daily.net(library, name_1, win)
        for name, (color, label) in rows.items():
            net = daily.net(library, name, win)
            if net is None:
                continue
            eq = (1.0 + net).cumprod()
            ax_e.plot(eq.index, eq, color=color, lw=1.4,
                      ls="--" if name == ANCHOR else "-",
                      label=f"{label}: {eq.iloc[-1] - 1:+.1%}")
            if name != name_1 and base_net is not None:
                joined = pd.concat([net, base_net], axis=1, join="inner").dropna()
                cum = (joined.iloc[:, 0] - joined.iloc[:, 1]).cumsum()
                ax_d.plot(cum.index, cum, color=color,
                          ls="--" if name == ANCHOR else "-",
                          lw=1.4, label=f"{label}: {cum.iloc[-1]:+.1%}")
        ax_e.axhline(1.0, color=MUT, lw=0.7)
        ax_e.set_ylabel("капитал, старт = 1")
        ax_e.set_title(f"{PRIMARY_ARM} / {impl}, {library}, окно {win} "
                       "(ретроспективное)", fontsize=9, loc="left")
        ax_e.legend(frameon=False, fontsize=7)
        ax_e.grid(axis="y", alpha=0.7)
        ax_e.xaxis.set_major_formatter(mdates.DateFormatter("%m.%y"))
        ax_d.axhline(0.0, color=INK, lw=0.9)
        ax_d.set_ylabel("накопленная разность против span=1")
        ax_d.set_title("первичное сравнение: сглаженная минус контроль",
                       fontsize=9, loc="left")
        ax_d.legend(frameon=False, fontsize=7)
        ax_d.grid(axis="y", alpha=0.7)
        ax_d.xaxis.set_major_formatter(mdates.DateFormatter("%m.%y"))
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"fig_primary_{impl}.{ext}")
        plt.close(fig)
        print(f"wrote fig_primary_{impl}.pdf|png")


# ---------------------------------------------------------------------------
# summary.md
# ---------------------------------------------------------------------------

def _f(value, spec: str) -> str:
    try:
        return format(float(value), spec) if value is not None and np.isfinite(
            float(value)) else "n/a"
    except (TypeError, ValueError):
        return "n/a"


def span1_parity_findings(out_root: Path) -> list[dict]:
    """Сверка контролей span=1 с exp30_extended_rankers (только чтение).

    Возвращает список расхождений: по протоколу (раздел 10.1) ema_raw@1 —
    тождество, ema_rank@1 — содержательное утверждение, чьё нарушение идёт в
    отчёт как находка про обработку связей, а не заглушается.
    """
    recs: list[dict] = []
    for library in LIBRARIES:
        for arm in ARMS:
            for impl in IMPLS:
                for win in WINDOWS:
                    a_path = (out_root / library
                              / f"daily_{variant_name(arm, impl, 1)}_{win}.csv")
                    b_path = EXP30_DIR / library / f"daily_{arm}_{win}.csv"
                    if not (a_path.is_file() and b_path.is_file()):
                        continue
                    a = pd.read_csv(a_path, index_col=0, parse_dates=True,
                                    float_precision="round_trip")["net"]
                    b = pd.read_csv(b_path, index_col=0, parse_dates=True,
                                    float_precision="round_trip")["net"]
                    if a.index.equals(b.index) and a.equals(b):
                        continue
                    same_idx = a.index.equals(b.index)
                    n_diff = int((a != b).sum()) if same_idx else -1
                    recs.append({
                        "library": library, "arm": arm, "impl": impl,
                        "window": win, "n_days": int(len(a)),
                        "n_diff_days": n_diff,
                        "first_diff": (str((a != b).idxmax().date())
                                       if same_idx and n_diff > 0
                                       else "индексы разошлись"),
                    })
    return recs


def turnover_before_after(variants: dict) -> pd.DataFrame:
    recs = []
    for library in LIBRARIES:
        for arm in ARMS:
            for impl in IMPLS:
                star = primary_span(variants, library, arm, impl)
                if star is None:
                    continue
                sel = selection_of(variants, library, arm, impl) or {}
                row = {"library": library, "arm": arm, "impl": impl,
                       "span": star, "alpha": sel.get("alpha"),
                       "target": sel.get("target"),
                       "reached": sel.get("reached"),
                       "monotone_on_ladder": sel.get("monotone_on_ladder")}
                for win in ("fit", "w202501"):
                    for span, tag in ((1, "before"), (star, "after")):
                        payload = variants[library].get(
                            variant_name(arm, impl, span))
                        card = (payload["windows"].get(win)
                                if payload is not None else None)
                        row[f"{win}_{tag}"] = (
                            card["contours"]["net"]["turnover_ann"]
                            if card else float("nan"))
                    row[f"{win}_ratio"] = (row[f"{win}_after"]
                                           / row[f"{win}_before"])
                recs.append(row)
    return pd.DataFrame(recs)


def write_summary(out_root: Path, variants: dict, metrics: pd.DataFrame,
                  paired: pd.DataFrame, rule: dict, turnover: pd.DataFrame,
                  sel_frame: pd.DataFrame, parity: list[dict]) -> None:
    lines = [
        f"# {PRESENTATION_ID}: EMA-сглаживание скорингов wf-рук, книга B2 k=3/n_drop=2",
        "",
        "Предрегистрация: `docs/protocol/exp31_score_smoothing.md` (заморожена до "
        "прогонов). Скоринги четырёх wf-рук взяты из `exp30_extended_rankers` без "
        "пересчёта моделей; сглаживание — EMA по прошлым барам (Gârleanu–Pedersen, "
        "trading rate α = 2/(span+1)), применённая к полной OOS-матрице до нарезки "
        "окон. Span выбран правилом выравнивания оборота с якорем `equal_rank_fit` "
        "на окне fit — без единой метрики результата.", "",
        "**Статус окон 2025+.** Отложенная выборка exp_22 вскрыта раньше; окна "
        "w202501 / w202601 / w202603 — ретроспективное расширение уже открытых "
        "данных, а не новый холдаут. Ни одно решение о span по ним не принималось.",
        "",
        "**Статус результата — описательный.** Боевой комбайнер остаётся "
        "`equal_rank` при любом исходе (решение П-21); `scripts/run_stage3.py` "
        "не меняется.", "",
    ]

    lines += ["## Выбранные span (правило 6.1: оборот не выше якоря на fit)", "",
              "| набор | рука | реализация | цель | S* | α | цель достигнута "
              "| лестница монотонна | оборот fit до | после | до/после w202501 |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in turnover.iterrows():
        lines.append(
            f"| {r['library']} | {r['arm']} | {r['impl']} | {_f(r['target'], '.1f')} "
            f"| {int(r['span'])} | {_f(r['alpha'], '.3f')} "
            f"| {'да' if r['reached'] else 'НЕТ (250 не хватило)'} "
            f"| {'да' if r['monotone_on_ladder'] else 'НЕТ (перебор 6.1)'} "
            f"| {_f(r['fit_before'], '.1f')} | {_f(r['fit_after'], '.1f')} "
            f"| {_f(r['w202501_before'], '.1f')} → {_f(r['w202501_after'], '.1f')} "
            f"({_f(r['w202501_ratio'], '.0%')}) |")
    lines.append("")
    nonmono = turnover[~turnover["monotone_on_ladder"].astype(bool)]
    if not nonmono.empty:
        details = []
        for _, r in nonmono.iterrows():
            sub = sel_frame[(sel_frame.library == r["library"])
                            & (sel_frame.arm == r["arm"])
                            & (sel_frame.impl == r["impl"])]
            by_span = dict(zip(sub["probe_span"], sub["probe_turnover"]))
            bumps = [f"{a}→{b} ({by_span[a]:.2f}→{by_span[b]:.2f})"
                     for a, b in zip(SPAN_LADDER, SPAN_LADDER[1:])
                     if a in by_span and b in by_span
                     and by_span[b] > by_span[a] + 1e-9]
            details.append(f"{r['library']}/{r['arm']}/{r['impl']}: рост на "
                           f"{'; '.join(bumps)}, выбран span={int(r['span'])}")
        lines += ["**Нарушение невозрастания оборота по лестнице.** "
                  "Для перечисленных пар S* выбран объявленным запасным путём "
                  "раздела 6.1 (полный целочисленный перебор, то же правило "
                  "«наименьший span с оборотом не выше цели»); последовательности "
                  "проб — в `span_selection.csv`:", ""]
        lines += [f"- {d}" for d in details]
        lines.append("")

    lines += ["## Находка теста 1: паритет span=1 с exp30", "",
              "Контроли `@span1` сверены с картами `exp30_extended_rankers` "
              "побитово (обе реализации, все руки, все окна)."]
    if not parity:
        lines += ["Расхождений нет: все контроли совпали побитово.", ""]
    else:
        lines += ["Расхождения (все остальные пары совпали побитово):", "",
                  "| набор | рука | реализация | окно | дней разошлось | из | "
                  "первый день |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {r['library']} | {r['arm']} | {r['impl']} | {r['window']} "
                  f"| {r['n_diff_days']} | {r['n_days']} | {r['first_diff']} |"
                  for r in parity]
        lines += ["",
                  "**Механизм** (`dual_rank.py`, `select_disjoint_sleeves`): "
                  "конфликт голов — имя одновременно в top-k длинной и короткой — "
                  "разрешается глобальным слиянием по паре (confidence, strength). "
                  "confidence — внутриголовная позиция, инвариант к монотонному "
                  "преобразованию скора; strength — робастный z сырых ЗНАЧЕНИЙ "
                  "скора, к перцентильному рангу НЕ инвариантен. На барах, где "
                  "конфликтное имя занимает одинаковую позицию в обеих головах, "
                  "ничья по confidence рвётся через strength, и после ранг-"
                  "преобразования — иначе: состав книги флипается, дальше "
                  "расхождение тянется гистерезисом удержания. Поэтому "
                  "каноническим контролем `@span1` (раздел 4 протокола: «обязан "
                  "побитово совпасть с exp30») служит книга сырого скора "
                  "(`ema_raw_s001`); книга `ema_rank_s001` посчитана и лежит в "
                  "артефактах, её отличие от канона показано строкой "
                  "`span1_parity_finding` в `paired_bootstrap.csv`.", ""]

    lines += [
        "## Обязательные оговорки протокола", "",
        "**Сглаживание поднимает и необучаемые руки тоже** (раздел 2 протокола): "
        "`equal_rank_wf` и `ic_blend_wf` при сглаживании тоже растут, поэтому "
        "сокращение разрыва до якоря `equal_rank_fit` — отдельный вопрос, а не "
        "следствие подтверждённой гипотезы. Даже полное подтверждение правила "
        "успеха не означает, что обучаемая рука догнала якорь.", "",
        "**Оборот зависит от дрейфа позиций** (раздел 6.2): "
        "`turnover_ann = mean(|tgt − cur|) × 252`, где `cur` — веса, снесённые "
        "реализованной доходностью с прошлого ребаланса. Правило выбора span "
        "поэтому «не использует ни одной метрики результата», а не «не видит "
        "доходностей вовсе»: дрейф действует одинаково на все руки и не может "
        "систематически подсказать, какая из них прибыльнее.", "",
    ]

    def _metric_of(library, win, name, contour, metric):
        sub = metrics[(metrics.library == library) & (metrics.window == win)
                      & (metrics.variant == name) & (metrics.contour == contour)]
        return sub.iloc[0][metric] if not sub.empty else float("nan")

    lines += ["## Три контура издержек рядом", "",
              "net — комиссия 3 бп; net_honest — плюс заём короткой ноги "
              "(2% годовых на короткий гросс, rebate) и 13% налог на дивиденды "
              "в шорте; net_ruonia — плюс RUONIA на свободные деньги. Оверлеи "
              "по исполненным весам, без повторной симуляции книги. У сглаженных "
              "рук честный контур наказывает слабее: заём пропорционален "
              "короткому гроссу и времени удержания, а не обороту.", ""]
    for library in LIBRARIES:
        for win in WINDOWS:
            sub = metrics[(metrics.library == library) & (metrics.window == win)
                          & (metrics.source == "exp31")]
            if sub.empty:
                continue
            note = (" (ретроспективное расширение)"
                    if win in RETROSPECTIVE_WINDOWS else "")
            lines += [f"### {library}, окно {win}{note}", "",
                      "| вариант | роль | net_pnl net | honest | ruonia "
                      "| sharpe(net) | mdd(net) | оборот | дней |",
                      "|---|---|---|---|---|---|---|---|---|"]
            anchor_row = metrics[(metrics.library == library)
                                 & (metrics.window == win)
                                 & (metrics.variant == ANCHOR)]
            if not anchor_row.empty:
                r = anchor_row.iloc[0]
                lines.append(
                    f"| {ANCHOR} (якорь) | anchor | {_f(r['net_pnl'], '+.1%')} "
                    f"| n/a | n/a | {_f(r['sharpe'], '+.2f')} "
                    f"| {_f(r['max_drawdown'], '.1%')} "
                    f"| {_f(r['turnover_ann'], '.0f')} | {int(r['n_days'])} |")
            shown = sub[sub.contour == "net"].sort_values(
                ["arm", "impl", "span"])
            for _, r in shown.iterrows():
                name = r["variant"]
                lines.append(
                    f"| {name} | {r['roles']} | {_f(r['net_pnl'], '+.1%')} "
                    f"| {_f(_metric_of(library, win, name, 'net_honest', 'net_pnl'), '+.1%')} "
                    f"| {_f(_metric_of(library, win, name, 'net_ruonia', 'net_pnl'), '+.1%')} "
                    f"| {_f(r['sharpe'], '+.2f')} | {_f(r['max_drawdown'], '.1%')} "
                    f"| {_f(r['turnover_ann'], '.0f')} | {int(r['n_days'])} |")
            lines.append("")

    lines += ["## Парный moving-block bootstrap", "",
              f"Разность ДНЕВНЫХ чистых доходностей (контур net), блок {BLOCK_LEN} "
              f"торговых дней, {N_BOOT} выборок, сид {BOOTSTRAP_SEED}. Из одних и "
              f"тех же перевыборок взяты квантили {CI:.0%} (вторичные) и "
              f"{CI_PRIMARY:.0%} (со-первичные, Бонферрони на семью из двух "
              "реализаций). Даты — inner join, пропуски нулями не заполняются.", ""]
    if not paired.empty:
        lines += ["| набор | окно | вариант | против | дней | средняя разность "
                  "| 90% CI | 95% CI | P(средн.<=0) |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for _, r in paired.iterrows():
            mark = " **<-- первичное**" if r["primary"] else ""
            lines.append(
                f"| {r['library']} | {r['window']} | {r['arm']}{mark} "
                f"| {r['reference']} | {int(r['n_days'])} "
                f"| {_f(r['mean_daily_diff'], '+.5f')} "
                f"| [{_f(r['ci90_low'], '+.5f')}, {_f(r['ci90_high'], '+.5f')}] "
                f"| [{_f(r['ci95_low'], '+.5f')}, {_f(r['ci95_high'], '+.5f')}] "
                f"| {_f(r['p_le_zero'], '.3f')} |")
        lines.append("")

    lines += ["## Правило успеха (раздел 9 протокола)", "",
              f"Первичное сравнение: `{PRIMARY_ARM}__<impl>@S*` против "
              f"`{PRIMARY_ARM}__<impl>@span1`, набор {PRIMARY['library']}, окно "
              f"{PRIMARY['window']}, контур {PRIMARY['contour']}. Обе реализации "
              "со-первичны; гипотеза подтверждена, только если все пять пунктов "
              "выполнены у одной и той же реализации.", ""]
    for impl in IMPLS:
        entry = rule["per_impl"].get(impl, {})
        lines += [f"### Реализация {impl} (S* = {entry.get('span')})", ""]
        if entry.get("checks"):
            lines += ["| условие | выполнено |", "|---|---|"]
            lines += [f"| {k} | {'да' if v else 'нет'} |"
                      for k, v in entry["checks"].items()]
            vals = entry.get("values", {})
            lines += ["", "Значения: "
                      + ", ".join(f"{k}={_f(v, '+.5g')}" for k, v in vals.items()
                                  if not isinstance(v, (list, tuple))), ""]
        else:
            lines += [f"Нет данных: {entry.get('error', 'неизвестно')}", ""]
    if rule.get("span_target_unreached"):
        lines += ["**span_target_unreached:** цель оборота не достигнута даже при "
                  f"span=250 у: {', '.join(sorted(rule['span_target_unreached']))}.",
                  ""]
    lines += [f"**Вердикт: {rule['verdict']}.**", "",
              "Фигуры: `figs/fig_span_curve_<набор>_<impl>` — оборот и чистая "
              "доходность как функция span (описательно, по образцу Приложения "
              "C.1 Novy-Marx–Velikov, НЕ основание выбора); `figs/fig_primary_"
              "<impl>` — капитал и накопленная разность первичного сравнения.",
              ""]
    (out_root / "summary.md").write_text("\n".join(lines))
    print("wrote summary.md")


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="отчёт exp31_score_smoothing")
    ap.add_argument("--out", default=str(COMB_ROOT / PRESENTATION_ID),
                    help="корень исследования (он же корень отчёта)")
    args = ap.parse_args(argv)
    out_root = Path(args.out) if Path(args.out).is_absolute() else ROOT / args.out
    if not out_root.is_dir():
        raise SystemExit(f"нет каталога исследования {out_root}: сначала "
                         "scripts/exp31_score_smoothing.py")
    sel_path = out_root / "span_selection.csv"
    if not sel_path.is_file():
        raise SystemExit(f"нет {sel_path}: сначала scripts/exp31_score_smoothing.py")
    figs = out_root / "figs"
    figs.mkdir(parents=True, exist_ok=True)

    variants = load_variants(out_root)
    for library in LIBRARIES:
        if not variants[library]:
            raise SystemExit(f"нет вариантов набора {library}: посчитайте оба "
                             "набора перед отчётом")
    sel_frame = pd.read_csv(sel_path)
    daily = DailyCache(out_root)

    metrics = metrics_table(out_root, variants)
    metrics.to_csv(out_root / "metrics.csv", index=False, float_format="%.6g")
    print(f"wrote metrics.csv ({len(metrics)} строк)")

    paired = paired_table(out_root, variants, daily)
    paired.to_csv(out_root / "paired_bootstrap.csv", index=False,
                  float_format="%.6g")
    print(f"wrote paired_bootstrap.csv ({len(paired)} строк)")

    rule = success_rule(variants, paired)
    (out_root / "success_rule.json").write_text(
        json.dumps(rule, indent=2, ensure_ascii=False, default=float))
    print(f"wrote success_rule.json (вердикт: {rule['verdict']})")

    turnover = turnover_before_after(variants)
    parity = span1_parity_findings(out_root)
    for r in parity:
        print(f"находка паритета span=1: {r['library']}/{r['arm']}/{r['impl']}/"
              f"{r['window']} — {r['n_diff_days']} дней из {r['n_days']}")
    _plot_span_curves(out_root, variants, sel_frame, figs)
    _plot_primary(out_root, variants, daily, figs)
    write_summary(out_root, variants, metrics, paired, rule, turnover, sel_frame,
                  parity)
    print(f"выход: {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
