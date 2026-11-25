"""Stage 3: combine the admitted factors and run the ТЗ champion.

Consumes the Stage-2 admitted list, orders candidates by their gate-window criterion, forms a
library from ALL admitted candidates (correlation clustering is a diagnostic only since
2026-07-29), combines the library into one composite score per stock, and
evaluates the champion through the full ТЗ protocol:

  * research card: walk-forward over 2014-01-01 .. gate-window end, long-only top-K book
    with RUONIA cash, T+1 fills, 0.03% fee, dividends*0.87, splits (tz_sim);
  * deferred sample: the same continuous protocol over 2025-01-01 .. data end, gated behind
    ALPHA_PARTITION=test, reported once;
  * both execution bases: close prices and vwap (ТЗ п.14 — 2 оценки, а не одна);
  * metric card per ТЗ п.7: Calmar (main), Sharpe over RUONIA, PnL, drawdown.

Combiner (П-21 of the audit): FIXED BEFORE THE RUNS, no race. equal_rank gives every library
factor the same weight and takes only its SIGN from the gate window, so stage 3 holds
no argmax at all. The race it replaced ran on a single year, where the standard error of a
Sharpe difference is about 1.7: it selected noise and spent a window on it. The ic_blend /
ic_blend_rolling / ridge / elasticnet / lightgbm / lambdarank modes stay callable for
descriptive comparison, never for selection. Writes experiments/exp_<N>/champion/.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # factor code resolves `from helper import *`
# Contour helper override (2026-07-17, exp_15/16): see run_stage2.py — ALPHA_HELPER_DIR
# points at the problem-dir snapshot whose helper the archive was evolved against;
# inserted ahead of the default. Unset -> behaviour unchanged.
_helper_dir = os.environ.get("ALPHA_HELPER_DIR", "").strip()
if _helper_dir:
    sys.path.insert(0, _helper_dir)

from foundation.panel_loader import load_panel
from foundation.holdout_lock import unlock_flag_path, assert_unlockable, mark_unlocked
from foundation.market_series import market_return, market_clean_enabled, ic_target
from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
from foundation.fitness_book import (BOOK_LABELS, book_scoped_criterion, fitness_book,
                                     normalize_book)
from foundation.splits import SIM_START, TRAIN_END, VAL_START, TEST_START, GATE_START, GATE_END
from foundation.universe import apply_universe
from foundation.tz_walkforward import (FULL_GRID, book_side, run_walkforward,
                                       selection_series, tz_metrics)
from factor_research.ic_metrics import residualize_returns, ic_series, icir, rank_ic
from factor_research import pool
from factor_portfolio.combiner import Combiner, _xs_zscore
from factor_portfolio.tz_sim import build_tz_data
from factor_portfolio.beta_neutral import simulate_beta_neutral

EXPERIMENTS = ROOT / "experiments"
RECENCY_HALFLIFE = int(os.environ.get("ALPHA_RECENCY_HALFLIFE", "252"))


# unlock_flag_path / assert_unlockable / mark_unlocked live in foundation.holdout_lock
# so the single-unlock discipline is one enforced gate shared with the diagnostics,
# not an unread breadcrumb (fixed 2026-07-23).


def _entrypoint(code: str):
    ns: dict = {}
    exec(compile(code, "<factor>", "exec"), ns)
    return ns["entrypoint"]


def _holdout_member_cards(library, evaluate):
    cards = {}
    for fid in library:
        try:
            cards[fid] = evaluate(fid, fid == library[0])
        except Exception as exc:
            if fid == library[0]:
                raise
            cards[fid] = {"error": str(exc)}
    return cards


def _factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:
    F = _entrypoint(code)(panel)
    F = F.unstack("secid") if isinstance(F, pd.Series) else F
    # A factor that returns a Series gets "secid" from the unstack; one that returns a wide
    # frame directly may leave the column axis unnamed (2 of exp_14's 36 admitted do). Mixing
    # both in one design matrix drops the level name, and every ladder arm then dies in
    # Combiner._to_X on unstack("secid"). Naming it here cannot change any number: it only
    # labels an axis that already held secids.
    if F.columns.name is None:
        F = F.rename_axis(columns="secid")
    return F.astype(float)


def _load_factors(exp_id: int) -> tuple[dict[str, dict], dict, dict | None]:
    base = EXPERIMENTS / f"exp_{exp_id}"
    facs: dict[str, dict] = {}
    for d in sorted((base / "all_elites").iterdir()):
        if not d.is_dir():
            continue
        try:
            facs[d.name] = {"id": d.name,
                            "code": (d / "strategy.py").read_text(),
                            "metrics": json.loads((d / "metrics.json").read_text())}
        except (OSError, json.JSONDecodeError):
            continue
    meta = {}
    if (base / "exp_meta.json").exists():
        try:
            meta = json.loads((base / "exp_meta.json").read_text())
        except json.JSONDecodeError:
            meta = {}
    stage2 = None
    if (base / "stage2_report.json").exists():
        try:
            stage2 = json.loads((base / "stage2_report.json").read_text())
        except json.JSONDecodeError:
            stage2 = None
    return facs, meta, stage2


# Combiner arms available for the DESCRIPTIVE comparison table. Nothing here selects the
# combiner: it is fixed to equal_rank before the runs (П-21). The comparison is printed on
# the gate window so a reader can see what the alternatives would have produced.
COMBINER_GRID: list[tuple[str, dict, str]] = [
    ("equal_rank", {}, "equal_rank"),
    ("ic_blend", {}, "ic_blend"),
    ("ic_blend_rolling", {}, "ic_blend_rolling"),
    ("ridge", {"alpha": 0.3}, "ridge_a0.3"),
    ("ridge", {"alpha": 1.0}, "ridge_a1.0"),
    ("ridge", {"alpha": 3.0}, "ridge_a3.0"),
    ("elasticnet", {"alpha": 0.5}, "enet_a0.5"),
    ("elasticnet", {"alpha": 1.0}, "enet_a1.0"),
    ("lightgbm", {"num_leaves": 15, "learning_rate": 0.05, "n_estimators": 100}, "lgbm_15l"),
    ("lightgbm", {"num_leaves": 7, "learning_rate": 0.05, "n_estimators": 100}, "lgbm_7l"),
    ("lightgbm", {"num_leaves": 7, "learning_rate": 0.03, "n_estimators": 300}, "lgbm_7l_slow"),
    ("lambdarank", {"num_leaves": 15, "learning_rate": 0.05, "n_estimators": 100}, "lambdarank"),
]


def _composite_on_panel(mode: str, panel: pd.DataFrame, code_by_id: dict[str, str],
                        weights: dict[str, float], cmb: "Combiner | None",
                        wides: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """Composite score matrix on a given panel for the chosen combiner mode.

    Pass precomputed factor wides to avoid re-executing every library factor per call:
    the val race and the multi-card champion reuse the same panel many times, and with a
    100-factor library each recomputation costs ~100 exec() runs.
    """
    if wides is None:
        wides = {fid: _factor_wide(code, panel) for fid, code in code_by_id.items()}
    if mode == "equal_rank":
        # П-21: the pre-registered combiner. F_comb = sum_f a_f * rank(F_f) with EQUAL
        # a_f over ALL library factors; `weights` carries only the direction of the
        # factor on the gate window, so its magnitude never enters. Ranks put factors of
        # different scales on one axis; centering keeps the composite cross-sectionally
        # neutral, exactly as the rank of a sum of ranks requires.
        # A missing factor value counts as the neutral 0, the same NaN policy as ic_blend
        # (`_xs_zscore(...).fillna(0.0)`). Summing raw NaN dropped a name from the composite
        # whenever ANY factor lacked it: 9.5 of 67 live names per day on a 239-factor library.
        out = None
        n = max(len(wides), 1)
        for fid, F in wides.items():
            sign = 1.0 if float(weights.get(fid, 1.0)) >= 0 else -1.0
            r = F.rank(axis=1, pct=True)
            term = (r.sub(r.mean(axis=1), axis=0)).fillna(0.0) * (sign / n)
            out = term if out is None else out + term
        assert out is not None
        return out
    if mode == "ic_blend":
        total = sum(abs(w) for w in weights.values()) or 1.0
        out = None
        for fid, F in wides.items():
            term = _xs_zscore(F) * (weights.get(fid, 0.0) / total)
            out = term if out is None else out + term
        assert out is not None
        return out
    if mode == "ic_blend_rolling":
        # causal rolling ICIR weights vs the tradable forward residual return
        ret = panel["ret"].unstack("secid")
        target = ic_target(ret, panel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
        skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
        fwd = target.shift(-skip)
        denom, out = None, None
        for fid, F in wides.items():
            ics = ic_series(F, fwd, method="spearman").reindex(ret.index)
            mu = ics.rolling(250, min_periods=125).mean()
            sd = ics.rolling(250, min_periods=125).std()
            w = (mu / sd.replace(0.0, np.nan)).shift(skip)
            a = w.abs().fillna(0.0)
            denom = a if denom is None else denom + a
            term = _xs_zscore(F).mul(w.fillna(0.0), axis=0)
            out = term if out is None else out + term
        assert out is not None and denom is not None
        return out.div(denom.replace(0.0, np.nan), axis=0)
    # ladder: frozen model, applied per panel
    assert cmb is not None
    cols = {fid: F.stack(future_stack=True) for fid, F in wides.items()}
    X = pd.DataFrame(cols)
    scores = cmb.predict(X)
    scores.index.names = ["begin", "secid"]
    return scores.unstack("secid")


def _train_xy(code_by_id: dict[str, str]) -> tuple[pd.DataFrame, pd.Series]:
    """TRAIN design matrix (factor columns) and forward residual-return target, built once."""
    # The physical train.parquet ends 2019-12-30; the 2020-2021 FIT years live in
    # val.parquet (splits.TRAIN_END = 2021-12-31). Load train_val and cap the design
    # matrix at TRAIN_END so the ladder trains on the full FIT span 2014-2021 without
    # leaking 2022-2023 VAL into its features.
    train = load_panel("train_val")
    ret_tr = train["ret"].unstack("secid")
    target_tr = ic_target(ret_tr, train,
                          beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    fwd = target_tr.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))
    cols = {fid: _factor_wide(code, train).stack(future_stack=True)
            for fid, code in code_by_id.items()}
    X = pd.DataFrame(cols)
    y = fwd.stack(future_stack=True).reindex(X.index)
    on_fit = X.index.get_level_values(0) <= TRAIN_END
    keep = y.notna() & on_fit
    return X[keep], y[keep]


def _fit_ladder(mode: str, code_by_id: dict[str, str], params: dict | None = None,
                xy: tuple[pd.DataFrame, pd.Series] | None = None) -> Combiner:
    """Fit a ladder model on TRAIN with recency weights (ТЗ п.14); xy may be precomputed."""
    X, y = xy if xy is not None else _train_xy(code_by_id)
    return Combiner(mode=mode, params=params or {}).fit(X, y, recency_halflife=RECENCY_HALFLIFE)


def _finite(x: object, default: float = 0.0) -> float:
    """Coalesce None / NaN / +-inf to `default`.

    A bare `float(x or default)` does NOT protect against NaN, because
    float('nan') is truthy, so the NaN flows into the sum and then into the
    library sort key -- and a NaN sort key silently corrupts the ordering
    (Timsort leaves elements unsorted). cross_span_ic_stability fails closed
    with ic_year_sign_frac_full = NaN, so this path is reachable in practice.
    """
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return v if np.isfinite(v) else default


def _crowding_report(series: dict[str, "np.ndarray"], *, corr_cut: float) -> dict:
    """Скученность библиотеки: сколько корреляционных семей и какова доля крупнейшей.

    Отбрасывать копии перестали (решение 2026-07-29: в смесь идут все допущенные факторы),
    поэтому риск обратный: одна многочисленная семья может занять смесь целиком, и композит
    станет её переименованием. Здесь этот риск измеряется, а не лечится: число семей при
    пороге corr_cut и доля крупнейшей семьи в равновзвешенной смеси.
    """
    if len(series) < 2:
        return {}
    labels = pool.cluster_labels(series, corr_cut=corr_cut)
    if not labels:
        return {}
    sizes: dict[int, int] = {}
    for lab in labels.values():
        sizes[lab] = sizes.get(lab, 0) + 1
    n = sum(sizes.values())
    biggest = max(sizes.values())
    return {"n_factors": int(n), "n_families": int(len(sizes)),
            "largest_family": int(biggest), "largest_share": float(biggest / n),
            "corr_cut": float(corr_cut),
            "family_sizes": sorted(sizes.values(), reverse=True)}


def _no_cluster_library(series: dict[str, "np.ndarray"], scores: dict[str, float],
                        max_lib: int) -> tuple[list[str], dict[str, int]]:
    """--no-cluster library (POST-02): every candidate is its own cluster.

    Admission gates, AST/value dedup and the stage-2 multiplicity counters
    (n_trials_dsr, PBO medoids) stay upstream (audit 2026-07-17 item 3 — those
    are TRIAL counters, not selection; removing them would make DSR/PBO
    anti-conservative). Here only the library formation changes: candidates are
    ordered by the V1 criterion and capped at --max-lib; cluster ids are the
    identity assignment over ALL candidates so the report stays consistent.
    """
    ranked = sorted(series, key=lambda f: scores.get(f, -1e18), reverse=True)
    return ranked[:max_lib], {fid: i + 1 for i, fid in enumerate(ranked)}


def _capacity(panel: pd.DataFrame, schedule: pd.DataFrame, equity: pd.Series,
              capital_scale: float = 1.0, adv_window: int = 60, flag_frac: float = 0.05) -> dict:
    """Coarse ТЗ capacity check: max single-name position versus ruble ADV.

    Position per name <= equity * min(1/top_k, 20%); compares the largest such position over
    the run against the 10th-percentile ADV of the universe (the tightest name a top-K book
    may have to enter).
    """
    if schedule.empty or equity.empty:
        return {"max_position_rub": float("nan"), "adv_p10_rub": float("nan"),
                "participation": float("nan"), "flagged": False}
    k_min = int(schedule["top_k"].min())
    w_max = min(1.0 / max(k_min, 1), 0.20)
    pos_max = float(equity.max()) * w_max * capital_scale
    value = panel["value"].unstack("secid")
    adv = value.rolling(adv_window, min_periods=adv_window // 3).median()
    adv_p10 = float(np.nanpercentile(adv.values, 10))
    part = pos_max / adv_p10 if adv_p10 > 0 else float("nan")
    return {"max_position_rub": pos_max, "adv_p10_rub": adv_p10,
            "participation_vs_p10_adv": part, "flagged": bool(part > flag_frac)}


# argparse does NOT validate defaults/choices against fitness-metric env names either
# (see run_stage2.py's _CRIT_ALIASES, same rationale): map ALPHA_FITNESS_METRIC values
# that are not a stage3 criterion onto one that is, so `crit` never becomes an unknown
# key ("ricir" is stage3's pre-existing case; tk_pnl_ulcer/tk_martin are the wf-contour's
# net-pnl-minus-ulcer / Martin-ratio fitness names, final-review fix C2). Module level so
# tests can import it directly without invoking main()/argparse.
# The stage3 LIBRARY is ranked COHERENTLY with each experiment's evolution fitness
# (2026-07-23 A/B/C design):
#   * tk_pnl_ulcer / tk_martin -> wf_fitness: the walk-forward OOS book fitness
#     (net_pnl - lambda*Ulcer of the stitched minitest test windows) -- the book contour.
#   * ricir -> rank_icir: annualized RankIC information ratio (mean IC / std IC).
#   * rank_ic -> rank_ic: mean Spearman RankIC vs the T+2 forward residual return
#     (decide t, fill t+1, earn t+1->t+2; shift by ic_skip_bars + horizon_bars = 2 bars).
# All three are computed on the V1 window from the same walk-forward, so the library order
# matches the objective the factor was evolved against.
#   * Пять объявленных формул (Э-3): f1_net_pnl и f5_martin судят книгу, поэтому идут в
#     calmar; f2_ic в rank_ic, f3_icir и f4_ricir в rank_icir. Без этих строк лончер,
#     передающий ALPHA_FITNESS_METRIC=f4_ricir, ронял стадию на неизвестном критерии.
#   * Книжные варианты (f1_net_pnl, f5_martin) зависят от КНИГИ прогона: значения ниже
#     верны для книги B1, а для B2 их перекрывает foundation.fitness_book, потому что
#     Calmar книги ТЗ описывает не ту книгу, на которой шла эволюция (см. resolve_criterion).
_CRIT_ALIASES = {"ricir": "rank_icir", "tk_pnl_ulcer": "wf_fitness", "tk_martin": "wf_fitness",
                 "f1_net_pnl": "calmar", "f2_ic": "rank_ic", "f3_icir": "rank_icir",
                 "f4_ricir": "rank_icir", "f5_martin": "calmar", "custom": "rank_ic"}
_CRIT_CHOICES = ("calmar", "sharpe", "rank_icir", "rank_ic", "wf_fitness", "stability",
                 "b2_net_pnl", "b2_sharpe")
# Критерии, которые читаются из карты книги B2 в отчёте стадии 2, а не считаются здесь
# заново: стадия 2 уже строит B2 на окне допуска для каждого кандидата (П-13).
_B2_CRITS = ("b2_net_pnl", "b2_sharpe")


def resolve_criterion(raw: str, book: str) -> str:
    """Критерий упорядочивания библиотеки для пары (значение --criterion, книга прогона).

    Книга перекрывает псевдоним только у книжных вариантов оценки. Явно
    названный критерий (`--criterion rank_icir`) книгой не трогается: он уже конкретен.
    """
    scoped = book_scoped_criterion(raw, book)
    return scoped if scoped is not None else _CRIT_ALIASES.get(raw, raw)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--top", type=int, default=20, help="fallback candidate cap when stage2 is absent")
    ap.add_argument("--criterion",
                    choices=list(_CRIT_CHOICES),
                    default=os.environ.get("ALPHA_FITNESS_METRIC", "calmar"),
                    help="library-ordering criterion, coherent with the evolution fitness. "
                         "'wf_fitness': walk-forward OOS book net_pnl - lambda*Ulcer (tk "
                         "contour). 'rank_ic': mean Spearman RankIC vs the T+2 forward "
                         "residual return on V1. 'rank_icir': RankIC information ratio. "
                         "'stability': block positivity + cross-span sign, tie-broken by "
                         "the gate-window book PnL. calmar/sharpe rank by that single "
                         "gate-window metric.")
    ap.add_argument("--corr-gate", type=float, default=0.70,
                    help="порог |corr| для ДИАГНОСТИКИ скученности библиотеки: по нему "
                         "считаются корреляционные семьи и доля крупнейшей из них в смеси. "
                         "На состав библиотеки не влияет, если не задан --library clustered")
    ap.add_argument("--max-lib", type=int, default=100,
                    help="cap the library at this many factors (portfolio width)")
    ap.add_argument("--library", choices=["all", "clustered"], default="all",
                    help="'all' (по умолчанию): в смесь идут ВСЕ допущенные факторы, "
                         "упорядоченные по критерию отбора и обрезанные по --max-lib. "
                         "'clustered': прежний режим, один представитель на корреляционную "
                         "семью (оставлен для сравнения, отбор от него становится "
                         "зависимым от порога)")
    ap.add_argument("--no-cluster", action="store_true",
                    help="устаревший псевдоним --library all (это и есть умолчание)")
    ap.add_argument("--combiner", default="equal_rank",
                    choices=["equal_rank", "ic_blend", "ic_blend_rolling", "ridge",
                             "elasticnet", "lightgbm", "lambdarank"],
                    help="pre-registered default equal_rank (П-21): equal weights over "
                         "ALL admitted library factors, sign from the gate window, no race "
                         "and no argmax. The other modes are research alternatives; picking one "
                         "is a deliberate, reportable deviation")
    ap.add_argument("--book", choices=["long_only", "long_short"], default="long_only",
                    help="ТЗ п.10 book for the champion: 'лонги' (default) or 'шорты' "
                         "(top-K long + bottom-K short, dollar-neutral, RUONIA+spread carry)")
    ap.add_argument("--evaluation-book", "--fitness-book", dest="fitness_book", choices=["b1", "b2"], default=fitness_book(),
                    help="книга, на которой шла ЭВОЛЮЦИЯ (ALPHA_FITNESS_BOOK). Под b2 "
                         "библиотека упорядочивается величинами бета-нейтральной книги, а "
                         "карта чемпиона получает её же заголовочной: иначе отбор шёл бы "
                         "по одной книге, а результат показывался по другой")
    ap.add_argument("--skip-holdout", action="store_true",
                    help="research card only; keep the deferred 2025+ sample untouched")
    ap.add_argument("--allow-ungated", action="store_true",
                    help="permit the archive-top fallback when stage2 admitted zero "
                         "candidates (research-only; the result is NOT gated)")
    args = ap.parse_args()
    # The book mode seams through the env: tz_walkforward reads it per TZParams build.
    os.environ["ALPHA_BOOK"] = "long_short" if args.book == "long_short" else "long"

    fit_book = normalize_book(args.fitness_book)
    crit = resolve_criterion(args.criterion, fit_book)
    # argparse не проверяет значение по умолчанию против choices: незнакомый
    # ALPHA_FITNESS_METRIC доехал бы до ранжирования библиотеки по несуществующему ключу.
    if crit not in _CRIT_CHOICES:
        raise SystemExit(
            f"--criterion={args.criterion!r} не является критерием stage-3. "
            f"Допустимо: {', '.join(_CRIT_CHOICES)}; "
            f"псевдонимы оценок: {', '.join(sorted(_CRIT_ALIASES))}")
    print(f"книга оценки прогона: {fit_book} ({BOOK_LABELS[fit_book]}); "
          f"критерий библиотеки: {crit}")
    # walk-forward book metrics carry no rank_icir key: the descriptive comparison and the
    # metric-card fallbacks always read a book metric
    race_crit = crit if crit in ("calmar", "sharpe") else "calmar"
    facs, meta, stage2 = _load_factors(args.exp)
    n_trials = int(meta.get("programs_stored", 0)) or len(facs)
    print(f"loaded {len(facs)} archived factors from exp_{args.exp}; n_trials={n_trials}; "
          f"criterion={crit}; combiner={args.combiner}")

    # 1) candidate set: Stage-2 admitted or archive top (legacy fallback)
    if stage2 and stage2.get("admitted"):
        cand_ids = [fid for fid in stage2["admitted"] if fid in facs]
        s2f = stage2.get("factors", {})
        print(f"stage2 admitted {len(cand_ids)} candidates (mode={stage2.get('mode')})")
    elif stage2 is not None and not args.allow_ungated:
        # stage2 RAN and admitted zero: an ungated "champion" from the archive top
        # would masquerade as a gated result in an unattended postrun. Fail loudly.
        print("stage2 admitted 0 candidates; refusing the ungated archive fallback "
              "(pass --allow-ungated for a research-only look)")
        return
    else:
        s2f = {}
        def _fit_of(f):
            m = f["metrics"]
            try:
                return float(m.get("fitness", m.get(crit, m.get("sharpe", -1e18))))
            except (TypeError, ValueError):
                return -1e18
        ranked = sorted(facs.values(), key=_fit_of, reverse=True)
        cand_ids = [f["id"] for f in ranked[:args.top]]
        print(f"WARNING: no stage2 report; using archive top {len(cand_ids)} "
              f"(run scripts/run_stage2.py first)")

    # 2) VAL: ТЗ walk-forward per candidate -> selection order + correlation series
    val_panel = load_panel("val", include_warmup=True)
    ret_val = val_panel["ret"].unstack("secid")
    target_val = ic_target(ret_val, val_panel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    # П-7/П-21: one gate window, one selection. The V1/V2 halves existed only to feed the
    # combiner race, which is gone; the library is clustered and ordered on the whole gate
    # window, minus the two boundary bars whose target lies in the deferred sample.
    val_dates = trim_window_tail(
        ret_val.index[(ret_val.index >= GATE_START) & (ret_val.index <= GATE_END)])
    fwd_val = target_val.loc[val_dates].shift(
        -(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))

    # Book-aware comparison series: long-only books are compared net of realized beta
    # (1-cash_frac)*mkt; a long-short book is already ~dollar-neutral and is compared on
    # raw net returns.
    book = book_side()
    gate_dates = val_dates
    mkt_val = market_return(val_panel).reindex(gate_dates).fillna(0.0)
    # T+2 forward residual return on the gate window: decide t, fill t+1, earn t+1->t+2
    # (the shift by ic_skip_bars + horizon_bars = 2 is already in fwd_val).
    fwd_gate = fwd_val.reindex(gate_dates)
    series, scores, tstats, icir_val, rankic_val = {}, {}, {}, {}, {}
    stab, pnl_ulcer = {}, {}   # stability primary + net_pnl - lambda*Ulcer tie-break (V1)
    for fid in cand_ids:
        try:
            # П-23: та же вселенная оценивания, что в оценке и в гейтах
            F_val = apply_universe(_factor_wide(facs[fid]["code"], val_panel), val_panel)
            rec = s2f.get(fid, {})
            wf = run_walkforward(val_panel, F_val, sim_start=GATE_START, sim_stop=GATE_END)
            sel = selection_series(wf.daily, mkt_val, book).reindex(gate_dates).fillna(0.0)
            series[fid] = sel.values
            icir_val[fid] = float(rec.get("rank_icir_val",
                                          icir(F_val.reindex(val_dates), fwd_val, method="spearman")))
            # RankIC: mean Spearman IC of the factor vs the T+2 forward residual return on
            # the gate window -- the library-ranking criterion (rank_ic) and the source of
            # the combiner SIGN (П-21). Computed directly so it honours the exact eval
            # protocol, not a possibly-stale stage2 field.
            rankic_val[fid] = _finite(rank_ic(F_val.reindex(gate_dates), fwd_gate), float("-inf"))
            # stability score (kept for the 'stability' criterion): positive-block frac +
            # cross-span IC sign consistency; tie-break net_pnl - lambda*Ulcer on V1.
            stab[fid] = (_finite(wf.metrics.get("block_pos_frac"))
                         + _finite(rec.get("ic_year_sign_frac_full")))
            pnl_ulcer[fid] = _finite(wf.metrics.get("pnl_ulcer_fitness"), float("-inf"))
            if crit == "wf_fitness":
                scores[fid] = pnl_ulcer[fid]        # walk-forward OOS book net_pnl - lambda*Ulcer
            elif crit == "rank_ic":
                scores[fid] = rankic_val[fid]
            elif crit == "stability":
                scores[fid] = stab[fid]
            elif crit == "rank_icir":
                scores[fid] = icir_val[fid]
            elif crit in _B2_CRITS:
                # Карта бета-нейтральной книги на окне допуска считается стадией 2 для
                # каждого кандидата (run_stage2._b2_card при ALPHA_STAGE2_B2=all). Кандидат
                # без неё выбывает из упорядочивания вместо того, чтобы получить ноль и
                # встать в середину списка: отсутствие числа это не средний результат.
                if crit not in rec:
                    raise KeyError(
                        f"в отчёте стадии 2 нет {crit}: критерий книги B2 требует "
                        f"ALPHA_STAGE2_B2=all (сейчас карта B2 не посчитана)")
                scores[fid] = _finite(rec[crit], float("-inf"))
            else:
                scores[fid] = float(rec.get(f"{crit}_val", wf.metrics[crit]))
            tstats[fid] = float(rec.get("ic_tstat_nw", scores[fid]))
        except Exception as exc:  # noqa: BLE001 - archived code is untrusted; skip failures
            print(f"  skip {fid[:8]}: {exc!r:.80}")

    # 3) Библиотека: в смесь идут ВСЕ допущенные факторы (решение 2026-07-29, режим по
    # умолчанию --library all). Прежний режим отбирал по одному представителю на
    # корреляционную семью, и это давало две беды разом: состав библиотеки зависел от
    # порога 0.70, выбранного вручную, а внутрисемейное усреднение, которое как раз гасит
    # шум отдельной оценки, терялось вместе с отброшенными копиями. Критерии допуска,
    # дедупликация по AST и счётчики множественности stage-2 стоят выше по потоку и
    # остаются: здесь меняется только формирование библиотеки.
    #
    # Корреляционные семьи всё равно считаются, но теперь как ДИАГНОСТИКА: в отчёт идёт
    # число семей и доля крупнейшей из них, чтобы скученная смесь была видна числом, а не
    # обнаруживалась постфактум по поведению композита.
    if args.library == "clustered":
        reps, cluster_assign = pool.cluster_library(series, tstats,
                                                    corr_cut=args.corr_gate,
                                                    max_clusters=args.max_lib)
        print(f"библиотека: режим clustered, {len(reps)} представителей семей")
    else:
        reps, cluster_assign = _no_cluster_library(series, scores, args.max_lib)
        print(f"библиотека: все допущенные факторы, {len(reps)} из {len(series)} "
              f"(порядок по критерию, потолок --max-lib {args.max_lib})")
    if crit == "stability":
        # primary: stability (block positivity + cross-span sign); tie-break: the
        # V1 net_pnl - lambda*Ulcer. Both computed above from the V1 walk-forward.
        library = sorted(reps, key=lambda f: (stab.get(f, 0.0), pnl_ulcer.get(f, float("-inf"))),
                         reverse=True)
    else:
        library = sorted(reps, key=lambda f: scores.get(f, -1e18), reverse=True)
    print(f"factor_library ({len(library)} факторов из {len(series)} допущенных, "
          f"режим {args.library}, book={book}): {[l[:8] for l in library]}")
    if not library:
        print("no factors survived; nothing to evaluate")
        return
    # Диагностика скученности: сколько корреляционных семей образуют факторы библиотеки и
    # какую долю смеси занимает крупнейшая. Ничего не отбрасывается, но если одна семья
    # держит половину смеси, композит это она и есть, и в отчёте это должно стоять числом.
    crowding = _crowding_report({fid: series[fid] for fid in library if fid in series},
                                corr_cut=args.corr_gate)
    if crowding:
        print(f"скученность библиотеки: {crowding['n_families']} семей на "
              f"{crowding['n_factors']} факторов, крупнейшая семья "
              f"{crowding['largest_family']} факторов "
              f"({crowding['largest_share']:.0%} смеси)")
    code_by_id = {fid: facs[fid]["code"] for fid in library}
    # Weights of the pre-registered combiner: equal in magnitude, direction taken from the
    # factor's RankIC on the gate window (П-21). ic_blend/ladder arms of the descriptive
    # comparison read the same dict and use its magnitude; equal_rank uses only the sign.
    def _direction(fid: str) -> float:
        for v in (icir_val.get(fid), rankic_val.get(fid)):
            if v is not None and np.isfinite(v) and abs(v) > 0:
                return float(v)
        return 1.0
    blend_w = {fid: _direction(fid) for fid in library}
    gate_signs = {fid: (1.0 if blend_w[fid] >= 0 else -1.0) for fid in library}

    # П-20: знак полного RankIC и знак квантильного разброса обязаны совпадать. Расхождение
    # означает, что ранжирование работает вне торгуемой зоны: книга держит десять имён из
    # сорока, а вердикт вынесен по всем парам кросс-секции. По такому фактору объявляется
    # расхождение, а не победитель, поэтому он называется в отчёте поимённо.
    s2_rows = (stage2 or {}).get("factors", {}) or {}
    sign_disagreement = [fid for fid in library
                         if s2_rows.get(fid, {}).get("sign_agreement_pass") is False]
    if sign_disagreement:
        print(f"ВНИМАНИЕ (П-20): у {len(sign_disagreement)} факторов библиотеки знак полного "
              f"RankIC расходится со знаком торгуемого хвоста: "
              f"{[f[:8] for f in sign_disagreement]}. По ним вердикт не выносится.")

    # П-21: no combiner race. The mode comes from --combiner (equal_rank by default) and is
    # fixed before the runs; nothing on the gate window is maximized over combiners. The
    # race this replaced picked an arm on a single year, where the standard error of a
    # Sharpe difference is about 1.7 — it spent a window on an argmax the sample cannot
    # resolve, and П-7 needs that window for admission only.
    chosen = chosen_mode = args.combiner
    cmb = None if chosen_mode in ("equal_rank", "ic_blend", "ic_blend_rolling") \
        else _fit_ladder(chosen_mode, code_by_id)
    print(f"combiner FIXED before the run (no race): {chosen}")

    champ_dir = EXPERIMENTS / f"exp_{args.exp}" / "champion"
    champ_dir.mkdir(parents=True, exist_ok=True)
    pool_pbo = stage2.get("pool_pbo") if stage2 else None

    def _card(panel: pd.DataFrame, sim_start, sim_stop, basis: str, tag: str,
              signal: pd.DataFrame | None = None, grid: dict | None = None,
              save_daily: bool = True) -> dict:
        comp = signal if signal is not None else _composite_on_panel(
            chosen_mode, panel, code_by_id, blend_w, cmb)
        wf = run_walkforward(panel, comp, sim_start=sim_start, sim_stop=sim_stop,
                             grid=grid or FULL_GRID, price_basis=basis)
        card = dict(wf.metrics)
        card["capacity"] = _capacity(panel, wf.schedule, wf.daily["equity"])
        sched_tail = wf.schedule.tail(3).copy()
        sched_tail["minitest_start"] = sched_tail["minitest_start"].astype(str)
        card["params_schedule_tail"] = sched_tail.to_dict("records")
        print(f"{tag:28s} calmar={card['calmar']:+.2f} sharpe={card['sharpe']:+.2f} "
              f"pnl={card['net_pnl']:+.1%} mdd={card['max_drawdown']:.1%} "
              f"cash={card['mean_cash_frac']:.0%} k~{card['mean_n_held']:.0f}")
        if save_daily:
            wf.daily.to_csv(champ_dir / f"daily_{tag}.csv")
        return card

    def _ls_card(panel: pd.DataFrame, start, tag: str,
                 signal: pd.DataFrame | None = None) -> dict:
        """HONEST Long/Short diagnostic (2026-07-09, exp_9 post-mortem): the composite
        in the continuous dollar-neutral book on RAW returns, net of short carry and the
        full-dividend short penalty. Two Sharpe conventions:
          sharpe          overlay alpha (spread-only carry, benchmark 0);
          sharpe_vs_cash  full RUONIA+spread on the short gross — the excess-over-cash
                          convention the tradable ТЗ book is scored on.
        The old idealized view (resid returns, no carry) is kept as sharpe_gross_resid:
        it measures gross cross-sectional alpha, NOT a tradable book."""
        from factor_portfolio.backtest import run_long_short
        from factor_portfolio import ls_frictions as fr
        from foundation.scoring import calmar_from_path, sharpe_from_returns
        comp = signal if signal is not None else _composite_on_panel(
            chosen_mode, panel, code_by_id, blend_w, cmb)
        bt = run_long_short(comp, panel, basis="raw")
        net = fr.apply_frictions(bt.net_returns, bt.weights, panel)
        net = net[net.index >= start].fillna(0.0)
        net_cash = fr.apply_frictions(bt.net_returns, bt.weights, panel,
                                      rebate_proceeds=False)
        net_cash = net_cash[net_cash.index >= start].fillna(0.0)
        bt_resid = run_long_short(comp, panel)
        net_resid = bt_resid.net_returns[bt_resid.net_returns.index >= start].fillna(0.0)
        mkt = market_return(panel).reindex(net.index).fillna(0.0)
        beta = float(np.cov(net.values, mkt.values, ddof=1)[0, 1] / mkt.values.var()) \
            if len(net) > 5 and mkt.values.var() > 0 else float("nan")
        path = (1.0 + net).cumprod()
        from foundation.trading_calendar import metric_observations
        card = {"sharpe": float(sharpe_from_returns(metric_observations(net).values)),
                "sharpe_vs_cash": float(sharpe_from_returns(metric_observations(net_cash).values)),
                "sharpe_gross_resid": float(sharpe_from_returns(metric_observations(net_resid).values)),
                "calmar": float(calmar_from_path(path.values)),
                "max_drawdown": float((1 - path / path.cummax()).max()),
                "net_pnl": float(path.iloc[-1] - 1.0),
                "realized_beta": beta,
                "turnover_mean": float(bt.turnover.reindex(net.index).mean())}
        print(f"{tag:28s} calmar={card['calmar']:+.2f} sharpe={card['sharpe']:+.2f} "
              f"vs_cash={card['sharpe_vs_cash']:+.2f} pnl={card['net_pnl']:+.1%} "
              f"beta={beta:+.2f}")
        return card

    def _b2_card(panel: pd.DataFrame, start, tag: str, stop=None,
                 signal: pd.DataFrame | None = None, save_daily: bool = True) -> dict:
        """Карта бета-нейтральной книги B2 (приложение А.3) по композиту библиотеки.

        Под --fitness-book b2 это ЗАГОЛОВОЧНАЯ карта прогона: эволюция оптимизировала
        именно эту книгу, и показывать вместо неё кривую long-only значило бы отчитываться
        не тем портфелем, который отбирали. Под b1 карта остаётся диагностикой рядом с
        _ls_card: она отвечает, сколько от результата даёт отбор, а сколько рыночная бета.

        Отличие от _ls_card: там непрерывная долларо-нейтральная книга на всех именах, здесь
        хвосты top-k/bottom-k с drop-n и веса, спроецированные на ортогональное дополнение
        к {1, beta}, то есть нейтральность по построению, а не по конструкции долларов.
        """
        comp = signal if signal is not None else _composite_on_panel(
            chosen_mode, panel, code_by_id, blend_w, cmb)
        b2 = simulate_beta_neutral(comp, panel, sim_start=start, sim_stop=stop)
        card = {k: float(v) for k, v in b2.metrics.items()}
        print(f"{tag:28s} sharpe={card['sharpe']:+.2f} pnl={card['net_pnl']:+.1%} "
              f"mdd={card['max_drawdown']:.1%} beta={card['realized_beta']:+.3f} "
              f"(t={card['realized_beta_tstat']:+.1f}) оборот={card['turnover_ann']:.0f}")
        if save_daily:
            # Дневной ряд книги B2 рядом с рядами книги B1: без него кривую капитала
            # рыночно-нейтрального бэктеста нечем рисовать, а сравнение книг сводится к
            # четырём числам вместо путей.
            path = (1.0 + b2.net).cumprod()
            pd.DataFrame({"net": b2.net, "equity": path}).to_csv(
                champ_dir / f"daily_{tag}.csv")
        return card

    out: dict = {
        "protocol": EVAL_PROTOCOL.fingerprint(),
        "book": args.book, "gates": (stage2 or {}).get("gates", "unknown"),
        # Книга, на которой шла эволюция, и её расшифровка: по отчёту должно быть видно,
        # что отбирали и что показано, без сверки с логом запуска.
        "fitness_book": fit_book, "fitness_book_label": BOOK_LABELS[fit_book],
        "criterion": crit, "combiner": chosen, "combiner_mode": chosen_mode,
        "combiner_fixed_before_run": True, "combiner_signs": gate_signs,
        # П-20: поимённо факторы, у которых знак полного RankIC разошёлся со знаком
        # торгуемого хвоста; по ним объявляется расхождение, а не результат
        "sign_disagreement": sign_disagreement,
        "library_clusters": {fid: cluster_assign.get(fid) for fid in series},
        "selection_window": f"{GATE_START:%Y-%m-%d}..{GATE_END:%Y-%m-%d} "
                            f"(admission + library, one argmax; no combiner race)",
        "holdout_note": "2024 was opened once on exp_11/exp_12 and now sits inside the "
                        "gate window; the deferred sample is 2025+",
        "n_trials": n_trials,
        "stage2_mode": (stage2 or {}).get("mode", "absent"), "pool_pbo": pool_pbo,
        "library": library,
        "library_mode": args.library,
        "library_crowding": crowding,
        "library_val_criterion": {fid: scores.get(fid) for fid in library},
        "library_val_icir": {fid: icir_val.get(fid) for fid in library},
    }

    # 3b) combiner comparison — descriptive only. The arms are scored on the gate-window
    # book so the report shows what the alternatives would have produced; the chosen
    # combiner stays the pre-registered one whatever this table says (П-21). Ladder arms
    # fit on TRAIN only (fitness span, recency weights).
    print(f"\n=== COMBINER COMPARISON, DESCRIPTIVE (selection window "
          f"{GATE_START:%Y-%m-%d} .. {GATE_END:%Y-%m-%d}, book={book}, ladder fit on TRAIN) ===")
    COMPARE = [c for c in COMBINER_GRID
               if c[2] in ("equal_rank", "ic_blend_rolling", "ic_blend", "ridge_a1.0", "lgbm_7l")]
    wides_cmp = {fid: _factor_wide(code, val_panel) for fid, code in code_by_id.items()}
    xy_cmp: tuple[pd.DataFrame, pd.Series] | None = None
    comparison: dict[str, dict] = {}
    for c_mode, c_params, c_label in COMPARE:
        try:
            if c_mode in ("equal_rank", "ic_blend", "ic_blend_rolling"):
                c_cmb = None
            else:
                if xy_cmp is None:
                    xy_cmp = _train_xy(code_by_id)
                c_cmb = _fit_ladder(c_mode, code_by_id, params=c_params, xy=xy_cmp)
            comp_cmp = _composite_on_panel(c_mode, val_panel, code_by_id, blend_w, c_cmb,
                                           wides=wides_cmp)
            wf_cmp = run_walkforward(val_panel, comp_cmp, sim_start=GATE_START,
                                     sim_stop=GATE_END)
            row: dict = {k: float(wf_cmp.metrics[k]) for k in
                         ("calmar", "sharpe", "net_pnl", "max_drawdown",
                          "mean_cash_frac", "mean_n_held")}
            print(f"  book[{c_label:16s}] calmar={row['calmar']:+.2f} "
                  f"sharpe={row['sharpe']:+.2f} pnl={row['net_pnl']:+.1%} "
                  f"mdd={row['max_drawdown']:.1%}")
            row["ls"] = _ls_card(val_panel, GATE_START, f"  LS[{c_label:14s}]",
                                 signal=comp_cmp)
            comparison[c_label] = row
        except Exception as exc:  # noqa: BLE001 - an arm may lack deps or data
            print(f"  compare[{c_label:16s}] failed: {exc!r:.70}")
    out["combiner_comparison"] = {
        "window": f"{GATE_START:%Y-%m-%d}..{GATE_END:%Y-%m-%d}",
        "ladder_fit": "train partition (fitness span), recency halflife "
                      f"{RECENCY_HALFLIFE}",
        "arms": comparison,
    }

    # 4) research card: ТЗ walk-forward over fit + gate window (both bases, п.14).
    # The composite is computed ONCE per panel and reused by every card on that panel.
    print(f"\n=== RESEARCH (walk-forward {SIM_START:%Y-%m-%d} .. {GATE_END:%Y-%m-%d}, combiner={chosen}) ===")
    tv_panel = load_panel("train_val")
    comp_tv = _composite_on_panel(chosen_mode, tv_panel, code_by_id, blend_w, cmb)
    for basis in ("close", "vwap"):
        out[f"research_{basis}"] = _card(tv_panel, SIM_START, None, basis,
                                         f"research[{basis}]", signal=comp_tv)
    # cost sweep of report Table 5: 3 bps base plus 10 and 30 bps levels
    for fee in (0.001, 0.003):
        grid_fee = dict(FULL_GRID) | {"commission": (fee,)}
        out[f"research_close_{int(fee * 1e4)}bps"] = _card(
            tv_panel, SIM_START, None, "close", f"research[{fee:.2%} fee]",
            signal=comp_tv, grid=grid_fee, save_daily=False)
    out["ls_diagnostic_research"] = _ls_card(tv_panel, SIM_START, "LS-diag research",
                                             signal=comp_tv)
    # Карта книги B2 на том же отрезке. Считается всегда: под b2 она заголовочная, под b1
    # отвечает, сколько результата даёт отбор без рыночной беты. Сбой книги не должен
    # ронять стадию, у которой всё остальное уже посчитано.
    try:
        out["research_b2"] = _b2_card(tv_panel, SIM_START, "research[B2]", signal=comp_tv)
    except Exception as exc:  # noqa: BLE001 - вторая книга это карта, а не гейт
        print(f"research[B2] failed: {exc!r:.70}")
        out["research_b2_error"] = f"{type(exc).__name__}: {exc}"

    # 5) deferred sample 2025+ (П-7), once, both bases
    if not args.skip_holdout:
        # single-use gate: refuse a second open BEFORE touching the deferred sample,
        # so a re-run cannot re-peek at the deferred sample or clobber test_metrics.json.
        assert_unlockable(args.exp)
        print(f"\n=== DEFERRED SAMPLE ({TEST_START:%Y-%m-%d} .. data end, locked) ===")
        os.environ["ALPHA_PARTITION"] = "test"
        mark_unlocked(args.exp)
        test_panel = load_panel("test", include_warmup=True)
        comp_te = _composite_on_panel(chosen_mode, test_panel, code_by_id, blend_w, cmb)
        for basis in ("close", "vwap"):
            out[f"holdout_{basis}"] = _card(test_panel, TEST_START, None, basis,
                                            f"holdout[{basis}]", signal=comp_te)
        for fee in (0.001, 0.003):
            grid_fee = dict(FULL_GRID) | {"commission": (fee,)}
            out[f"holdout_close_{int(fee * 1e4)}bps"] = _card(
                test_panel, TEST_START, None, "close", f"holdout[{fee:.2%} fee]",
                signal=comp_te, grid=grid_fee, save_daily=False)
        out["ls_diagnostic_holdout"] = _ls_card(test_panel, TEST_START, "LS-diag holdout",
                                                signal=comp_te)
        try:
            out["holdout_b2"] = _b2_card(test_panel, TEST_START, "holdout[B2]",
                                         signal=comp_te)
        except Exception as exc:  # noqa: BLE001 - см. research_b2
            print(f"holdout[B2] failed: {exc!r:.70}")
            out["holdout_b2_error"] = f"{type(exc).__name__}: {exc}"
        best_id = library[0]
        out["best_factor_id"] = best_id
        # The deferred panel is already open and the library is frozen. Keep the
        # existing champion result and publish the same close-book card per member.
        dates = test_panel.index.get_level_values("begin")
        evaluated = dates[dates >= TEST_START]
        out["component_holdout_period"] = [str(evaluated.min().date()), str(evaluated.max().date())]
        def member_card(fid, keep_daily):
            return _card(test_panel, TEST_START, None, "close", f"best {fid[:8]}",
                         signal=_factor_wide(code_by_id[fid], test_panel), save_daily=keep_daily)
        cards = out["component_holdout_close"] = _holdout_member_cards(library, member_card)
        out["best_factor_holdout_close"] = cards[best_id]

    # research-only passes (watcher interim looks) must not clobber the final holdout file
    out_name = "research_metrics.json" if args.skip_holdout else "test_metrics.json"
    (champ_dir / out_name).write_text(json.dumps(out, indent=2, default=float))
    print(f"\nwrote {champ_dir}/{out_name} (+ daily_*.csv)")


if __name__ == "__main__":
    main()
