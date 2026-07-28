"""Stage 2: statistical filters of report Table 4 over the evolution archive.

Sits between build_experiment.py (archive from Redis) and run_stage3.py (champion on TEST).
Every archived factor is re-executed and judged on the VAL partition, which the train-only
evolution fitness never saw:

Конъюнкция допуска после правок П-6, П-9, П-10, П-11 отчёта об аудите (2026-07-28):

  * behavioral look-ahead check: static source scan + prefix-replay consistency (hard gate);
  * ДВУСТОРОННИЙ |t_NW| ряда дневных IC на форвардных резидуальных доходностях (П-6):
    знак фактора выбирается по данным, поэтому односторонний тест переоценивал значимость;
    знак записывается отдельным полем;
  * поправка на множественность Бенджамини-Хохберга, где m это число ИСПРОБОВАННЫХ
    программ прогона, а не число выживших элит (П-9, П-11б);
  * IC-stability БЕЗ годового компонента на окне допуска (П-11а: на двухлетнем окне доля
    лет принимает три значения и порог 0.75 означает не то, что записано) плюс
    cross_span_ic_stability на девяти годах обучения и допуска, теперь жёсткая при любом
    наборе порогов (П-6);
  * block_pos_frac по тест-окнам, когда включён соответствующий режим (П-10).

Диагностика, выведенная из конъюнкции (П-9, маржинальный отсев ноль на трёх архивах):
Deflated Sharpe, rank autocorrelation, ICIR-tripwire, fit-consistency, потолок просадки
окна обучения, worst_block_mdd (П-10), ADF, style-overlap.

Pool-level PBO считается по рядам IC, то есть по величине, по которой идёт отбор (П-12);
значение на доходностях книги остаётся полем отчёта.

The report's literal thresholds are strict enough that a short run may admit nothing, so the
default mode falls back to the leak-clean candidates ranked by NW t-stat (loud warning);
--strict enforces the hard gates verbatim. Writes experiments/exp_<N>/stage2_report.{json,md}
and the admitted id list consumed by run_stage3.py.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # factor code resolves `from helper import *`
# Contour helper override (2026-07-17, exp_15/16): archives evolved against a problem-dir
# SNAPSHOT (src/alpha_factors_tk_*) may use helper operators the base helper does not
# export (seed_pools re-exports such as SLOPE_T / RSQUARE_T). ALPHA_HELPER_DIR points at
# that problem dir and is inserted AHEAD of the default so `from helper import *` (and
# the snapshot's embedded seed_pools package) resolve against the helper the candidates
# were written for. Unset -> behaviour unchanged.
_helper_dir = os.environ.get("ALPHA_HELPER_DIR", "").strip()
if _helper_dir:
    sys.path.insert(0, _helper_dir)

from foundation.panel_loader import load_panel
from foundation.market_series import market_return, market_clean_enabled, ic_target, target_mode
from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
from foundation.splits import SIM_START, TRAIN_END, VAL_START, GATE_START, GATE_END
from foundation.universe import apply_universe
import foundation.tz_walkforward as tzwf
from foundation.tz_walkforward import book_side, run_walkforward, selection_series
from factor_research.ic_metrics import (residualize_returns, ic_series, icir,
                                        quantile_spread)
from factor_research import pool
from factor_research.dedup import DEFAULT_THRESHOLD, dedup_codes
from factor_research.leakcheck import check_factor_code
from factor_portfolio.beta_neutral import simulate_beta_neutral
from factor_portfolio.stage2_book import (BOOKS_WITH_BLOCK_METRICS,
                                          book_emits_block_metrics,
                                          stage2_book, topk_v1_book)

EXPERIMENTS = ROOT / "experiments"


def _entrypoint(code: str):
    ns: dict = {}
    exec(compile(code, "<factor>", "exec"), ns)
    return ns["entrypoint"]


def _factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:
    F = _entrypoint(code)(panel)
    return F.unstack("secid") if isinstance(F, pd.Series) else F


def _load_archive(exp_id: int) -> tuple[list[dict], dict]:
    base = EXPERIMENTS / f"exp_{exp_id}"
    facs = []
    for d in sorted((base / "all_elites").iterdir()):
        if not d.is_dir():
            continue
        try:
            facs.append({"id": d.name,
                         "code": (d / "strategy.py").read_text(),
                         "metrics": json.loads((d / "metrics.json").read_text())})
        except (OSError, json.JSONDecodeError):
            continue
    meta = {}
    meta_path = base / "exp_meta.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text())
        except json.JSONDecodeError:
            meta = {}
    return facs, meta


def _style_signals(panel_val: pd.DataFrame, val_dates: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    """Canonical style factors on the val grid, flattened for style_overlap.

    Momentum 12-1, 1-month reversal, 21-bar volatility, 250-bar market beta, log size,
    Amihud illiquidity: the known premia of the report's 'пересечение со стилями' row.
    """
    px = panel_val["adj_close"].unstack("secid")
    ret = panel_val["ret"].unstack("secid")
    mkt = market_return(panel_val)
    value = panel_val["value"].unstack("secid")
    close = panel_val["close"].unstack("secid")

    mom = (px.shift(21) / px.shift(252) - 1.0).rank(axis=1, pct=True)
    rev = -(px / px.shift(21) - 1.0).rank(axis=1, pct=True)
    vol = ret.rolling(21, min_periods=10).std().rank(axis=1, pct=True)
    cov = ret.rolling(250, min_periods=125).cov(mkt)
    var = mkt.rolling(250, min_periods=125).var()
    beta = cov.div(var, axis=0).rank(axis=1, pct=True)
    illiq = (ret.abs() / value.where(value > 0)).rolling(21, min_periods=10).mean().rank(axis=1, pct=True)

    styles = {"momentum": mom, "reversal": rev, "volatility": vol, "beta": beta, "liquidity": illiq}

    shares_path = ROOT / "data" / "raw" / "shares.csv"
    if shares_path.exists():
        sdf = pd.read_csv(shares_path)
        shares = dict(zip(sdf["secid"].astype(str).str.upper(),
                          pd.to_numeric(sdf["shares_out"], errors="coerce")))
        mcap = close.mul(pd.Series(shares).reindex(close.columns), axis=1)
        styles["size"] = np.log(mcap.where(mcap > 0)).rank(axis=1, pct=True)

    grid_cols = ret.columns
    return {name: w.loc[val_dates].reindex(columns=grid_cols).values.ravel()
            for name, w in styles.items()}


STAGE2_B2 = os.environ.get("ALPHA_STAGE2_B2", "all").strip().lower()
if STAGE2_B2 not in ("all", "admitted", "off"):
    raise SystemExit(f"ALPHA_STAGE2_B2={STAGE2_B2!r}: допустимо all, admitted или off")


def _b2_card(F_val: pd.DataFrame, val_panel: pd.DataFrame) -> dict:
    """Метрики бета-нейтральной книги B2 на окне допуска (П-13); сбой не роняет кандидата."""
    try:
        b2 = simulate_beta_neutral(F_val, val_panel, sim_start=GATE_START, sim_stop=GATE_END)
        return {f"b2_{k}": float(v) for k, v in b2.metrics.items()}
    except Exception as exc:  # noqa: BLE001 - вторая книга не должна ронять кандидата
        return {"b2_error": f"{type(exc).__name__}: {exc}"}


def require_block_metric_book(gates: str, book: str,
                              block_consistency: bool = False) -> None:
    """Startup guard, review fix to Task 5: fail loudly instead of silently.

    The block-consistency gate (pool.block_consistency_gate, folded into
    pool.gate_regime_admit) reads block_pos_frac/worst_block_mdd from each
    candidate's book metrics. A book layer that does not emit them would make
    every candidate's block_consistency_pass False, and the gate would silently
    admit nothing (Task 5 report, Concern 2). Since 2026-07-28 both shipped
    layers emit the two fields, so the check keys off the layer's declared
    capability instead of naming topk: a layer added later is absent from
    stage2_book.BOOKS_WITH_BLOCK_METRICS and still exits here.

    `book` is the resolved stage2 book LAYER ("tz"/"topk", the return value of
    factor_portfolio.stage2_book.stage2_book()), not the long/long_short
    selection book (book_side()) used elsewhere in main().
    """
    if not (gates == "wf_relaxed" or block_consistency):
        return
    if book_emits_block_metrics(book):
        return
    trigger = "--gates wf_relaxed" if gates == "wf_relaxed" else "--block-consistency"
    raise SystemExit(
        f"{trigger} needs per-test-window metrics (block_pos_frac/"
        f"worst_block_mdd); stage-2 book layer {book!r} does not emit them. "
        f"Layers that do: {', '.join(BOOKS_WITH_BLOCK_METRICS)}.")


def gate_panel_name(gate_start: pd.Timestamp) -> str:
    """Physical panel to load for the stage-2 gate window (GATE_START..GATE_END).

    train.parquet and val.parquet are frozen physical files: train covers data-start
    through 2019-12-30, val covers 2020-01-03 through 2023-12-29 (confirmed on disk),
    independent of the env-driven GATE_START/VAL_START constants layered on top of them.
    When GATE_START predates the val file's own physical start (2020-01-01, hardcoded
    here on purpose: this is the frozen file boundary, not the configurable VAL_START,
    which the new wf-contour moves to 2022-01-01), load_panel("val") cannot supply the
    earlier years the gate window asks for at all; its warmup only reaches about 300
    trading days back from 2020-01-01, not to 2014. load_panel("train_val") (TRAIN+VAL
    concatenated, still excluding TEST) has every year the gate window could ever
    request while keeping the TEST holdout closed. Old-contour default
    (GATE_START=2020-01-01) hits the else branch, unchanged (final-review fix C1).
    """
    return "train_val" if gate_start < pd.Timestamp("2020-01-01") else "val"


# argparse does NOT validate defaults against choices: map fitness-metric names to
# their selection criteria so running under the evolution env (e.g.
# ALPHA_FITNESS_METRIC=ricir, or the wf-contour's tk_pnl_ulcer/tk_martin) cannot
# inject an unknown --criterion default. Module level so tests can import it directly
# without invoking main()/argparse (final-review fix C2).
_CRIT_ALIASES = {"ricir": "rank_icir", "net_pnl": "calmar",
                 "martin": "calmar", "tk_pnl_ulcer": "calmar", "tk_martin": "calmar",
                 # Пять объявленных формул (Э-3, П-1/П-18). Без этих строк лончер,
                 # передающий ALPHA_FITNESS_METRIC=f4_ricir, ронял КАЖДОГО кандидата на
                 # KeyError('f4_ricir_val') и отчёт получался пустым.
                 "f1_net_pnl": "calmar", "f2_ic": "rank_ic", "f3_icir": "rank_icir",
                 "f4_ricir": "rank_icir", "f5_martin": "calmar"}
_CRIT_CHOICES = ("calmar", "sharpe", "rank_icir", "rank_ic")


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage-2 statistical filters (report Table 4).")
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--top", type=int, default=0, help="cap candidates by archive fitness; 0 = all")
    _crit_env = os.environ.get("ALPHA_FITNESS_METRIC", "calmar").strip().lower()
    ap.add_argument("--criterion", choices=list(_CRIT_CHOICES),
                    default=_CRIT_ALIASES.get(_crit_env, _crit_env),
                    help="selection criterion (report: Sharpe or Calmar; rank_icir for "
                         "the IC-fitness contour)")
    # Two EXPLICIT gate regimes (feedback 2026-07-02): the relaxed exploration thresholds
    # must never be mistaken for the report-literal ones. --gates picks the preset; any
    # individual flag below still overrides its preset value.
    #   research_relaxed (default): calibrated on exp_2 so a diverse ~100-factor library
    #                               can form (t>=2.0, DSR>=0.5, ADF 0.25, autocorr>=0.7);
    #   paper_strict:               Table-4 verbatim (t>=3.0, DSR>=0.95, ADF 0.5,
    #                               autocorr>=0.8, no soft fallback) — the reporting mode.
    #   ensemble (2026-07-09):      thresholds for ENSEMBLE MEMBERS, not standalone
    #                               deployables (t>=1.0, DSR>=0.1, FDR q=0.25): a weak
    #                               but uncorrelated factor adds value through the
    #                               combiner (IR ~ IC*sqrt(B)); exp_9 admitted 7/162
    #                               under research_relaxed and starved the library.
    #   wf_relaxed (Task 5):        research_relaxed's loose multiplicity (t>=2.0,
    #                               DSR>=0.5, autocorr>=0.7, FDR q=0.10) but promotes
    #                               stab9y (cross_span_ic_stability, diagnostic under
    #                               research_relaxed) to a HARD gate, same as
    #                               paper_strict, and ADDS a walk-forward
    #                               block-consistency hard gate (block_pos_frac >=
    #                               ALPHA_BLOCK_POS_MIN, worst_block_mdd <=
    #                               ALPHA_WORST_BLOCK_MDD) on top.
    ap.add_argument("--gates", choices=["research_relaxed", "paper_strict", "ensemble",
                                       "wf_relaxed"],
                    default="research_relaxed",
                    help="threshold preset; the chosen regime is stamped into the report")
    ap.add_argument("--block-consistency", action="store_true",
                    help="hard-gate per-test-window stability under ANY preset: the "
                         "candidate must end net positive on at least ALPHA_BLOCK_POS_MIN "
                         "of the test windows spanning the selection period and must not "
                         "draw down past ALPHA_WORST_BLOCK_MDD inside any single window. "
                         "Window length is ALPHA_WF_TEST, step ALPHA_WF_STEP. Implied by "
                         "--gates wf_relaxed; run_alpha.sh --walkforward passes it")
    ap.add_argument("--tstat-gate", type=float, default=None,
                    help="NW t-stat admission level (relaxed 2.0 / strict 3.0)")
    ap.add_argument("--adf-alpha", type=float, default=0.05)
    ap.add_argument("--adf-pass-frac", type=float, default=None,
                    help="share of per-stock ADF passes required (relaxed 0.25 / strict 0.5)")
    ap.add_argument("--dsr-gate", type=float, default=None,
                    help="Deflated Sharpe floor (relaxed 0.5 / strict 0.95)")
    ap.add_argument("--autocorr-gate", type=float, default=None,
                    help="rank-autocorr floor (relaxed 0.7 / strict 0.8)")
    ap.add_argument("--icir-upper", type=float, default=0.6,
                    help="daily-ICIR tripwire (on 49 names the old 1.0 could never fire)")
    ap.add_argument("--fdr-q", type=float, default=None,
                    help="Benjamini-Hochberg FDR level for the relaxed-mode IC gate "
                         "(relaxed 0.10 / ensemble 0.25)")
    ap.add_argument("--fit-calmar-min", type=float, default=0.0,
                    help="cross-partition sanity floor (deviation #10): the archive "
                         "fit-span calmar must EXCEED this or the candidate is "
                         "inadmissible; -inf disables for archives without metric cards")
    ap.add_argument("--full-span-year-frac", type=float, default=0.6,
                    help="deviation #10 level 2: share of fit+V1 years whose mean IC "
                         "must carry the V1 sign (hard gate in paper_strict, "
                         "diagnostic in research_relaxed)")
    ap.add_argument("--style-flag", type=float, default=0.6)
    ap.add_argument("--book", choices=["long_only", "long_short"], default=None,
                    help="selection book; default follows ALPHA_BOOK so gates can't "
                         "silently diverge from the fitness/champion book")
    ap.add_argument("--allow-fallback", action="store_true",
                    help="permit the soft fallback (top-N leak-clean by t) when the hard "
                         "gates admit nothing; pre-registered runs must NOT set this")
    ap.add_argument("--fallback-top", type=int, default=100,
                    help="soft mode: leak-clean candidates kept when hard gates admit nothing")
    ap.add_argument("--dedup-threshold", type=float, default=DEFAULT_THRESHOLD,
                    help="AST structural-similarity cut for near-clones (0 disables)")
    ap.add_argument("--strict", action="store_true", help="hard Table-4 gates, no fallback")
    ap.add_argument("--market", choices=["resid", "noresid"],
                    default=os.environ.get("ALPHA_MARKET_CLEAN", "resid"))
    args = ap.parse_args()
    # argparse не проверяет ЗНАЧЕНИЕ ПО УМОЛЧАНИЮ против choices, поэтому незнакомый
    # ALPHA_FITNESS_METRIC доезжал до цикла по кандидатам и падал там на каждом
    # KeyError('<crit>_val'), оставляя пустой отчёт. Падаем один раз и внятно.
    if args.criterion not in _CRIT_CHOICES:
        raise SystemExit(
            f"--criterion={args.criterion!r} не является критерием stage-2 "
            f"(ALPHA_FITNESS_METRIC={_crit_env!r}). Допустимо: {', '.join(_CRIT_CHOICES)}; "
            f"псевдонимы фитнесов: {', '.join(sorted(_CRIT_ALIASES))}")

    _PRESETS = {"research_relaxed": {"tstat_gate": 2.0, "dsr_gate": 0.5,
                                     "adf_pass_frac": 0.25, "autocorr_gate": 0.7,
                                     "fdr_q": 0.10},
                "paper_strict": {"tstat_gate": pool.HLZ_TSTAT, "dsr_gate": 0.95,
                                 "adf_pass_frac": 0.5, "autocorr_gate": 0.8,
                                 "fdr_q": 0.10},
                "ensemble": {"tstat_gate": 1.0, "dsr_gate": 0.1,
                             "adf_pass_frac": 0.25, "autocorr_gate": 0.7,
                             "fdr_q": 0.25},
                "wf_relaxed": {"tstat_gate": 2.0, "dsr_gate": 0.5,
                              "adf_pass_frac": 0.25, "autocorr_gate": 0.7,
                              "fdr_q": 0.10}}
    for key, val in _PRESETS[args.gates].items():
        if getattr(args, key) is None:
            setattr(args, key, val)
    if args.criterion == "rank_icir" and args.gates == "research_relaxed":
        print("hint: the IC-fitness contour usually pairs with --gates ensemble")
    if args.gates == "paper_strict":
        args.strict = True          # verbatim mode never soft-falls-back
    if args.book:
        os.environ["ALPHA_BOOK"] = "long_short" if args.book == "long_short" else "long"
    book = book_side()
    # V1 book layer (audit 2026-07-17 item 1): ALPHA_STAGE2_BOOK=tz (default,
    # legacy walk-forward — behaviour unchanged) or topk (one-pass top-k/drop-1
    # simulator of the exp_15/16 contour). The top-k book is long-only by
    # construction, so it cannot pair with a long_short selection book.
    book_layer = stage2_book()
    if book_layer == "topk" and book == "long_short":
        raise SystemExit("ALPHA_STAGE2_BOOK=topk is a long-only book; "
                         "it cannot be combined with --book long_short")
    # Review fix (Task 5 follow-up): wf_relaxed's block-consistency gate reads
    # block_pos_frac/worst_block_mdd from the tz book only; under topk it
    # would otherwise silently admit nothing (Task 5 report, Concern 2).
    require_block_metric_book(args.gates, book_layer, args.block_consistency)
    if book_layer != "tz":
        print(f"stage2 V1 book layer: {book_layer} "
              f"(simulate_topk_dropout; audit 2026-07-17 action item 1)")

    clean = market_clean_enabled(args.market)
    crit = args.criterion
    factors, meta = _load_archive(args.exp)
    # archive order: the launch criterion (fitness key when present, raw criterion otherwise)
    def _fit_of(f):
        m = f["metrics"]
        try:
            return float(m.get("fitness", m.get(crit, m.get("sharpe", -1e18))))
        except (TypeError, ValueError):
            return -1e18
    factors.sort(key=_fit_of, reverse=True)
    if args.top:
        factors = factors[:args.top]
    # Structural dedup BEFORE any evaluation: rename/nudge clones of one formula waste
    # compute and would later crowd the correlation gate. Keep the best by archive criterion.
    dup_records: dict[str, dict] = {}
    if args.dedup_threshold > 0 and len(factors) > 1:
        codes = {f["id"]: f["code"] for f in factors}
        crit_scores = {f["id"]: float(f["metrics"].get("fitness",
                       f["metrics"].get(crit, f["metrics"].get("sharpe", -1e18))))
                       for f in factors}
        _, dup_records = dedup_codes(codes, crit_scores, threshold=args.dedup_threshold)
        if dup_records:
            print(f"AST dedup: dropped {len(dup_records)} structural clone(s) "
                  f"at threshold {args.dedup_threshold:.2f}:")
            for fid, rec in dup_records.items():
                print(f"  {fid[:8]} ~ {rec['dup_of'][:8]} (sim {rec['similarity']:.2f})")
        factors = [f for f in factors if f["id"] not in dup_records]

    n_trials = int(meta.get("programs_stored", 0)) or len(factors)
    sr_var_trials = None
    sharpes_meta = meta.get("valid_sharpes_annualized") or []
    if len(sharpes_meta) > 3:
        # archive sharpes are annualized; DSR works on per-bar SR => scale variance by 1/252
        sr_var_trials = float(np.var(np.asarray(sharpes_meta, dtype=float) / math.sqrt(252.0), ddof=1))
    print(f"stage2: exp_{args.exp}, {len(factors)} candidates, n_trials={n_trials}, "
          f"market={'resid' if clean else 'raw'}, target={target_mode()}, strict={args.strict}")

    # Окно допуска целиком (П-7: 2023-2024, один статистический отбор, гонки комбайнера
    # больше нет). Хвост окна режется на boundary_skip_bars = 2 бара: цель последних баров
    # лежит уже в отложенной выборке.
    # gate_panel_name (final-review fix C1): the new wf-contour's GATE_START=2014-01-01
    # predates the physical val.parquet boundary, so the gate/walk-forward/block metrics
    # need train_val (2013-2024, still excludes TEST), not the frozen val partition alone.
    val_panel = load_panel(gate_panel_name(GATE_START), include_warmup=True)
    ret_val = val_panel["ret"].unstack("secid")
    target_val = ic_target(ret_val, val_panel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars,
                           clean_mode=args.market)
    val_dates = trim_window_tail(
        ret_val.index[(ret_val.index >= GATE_START) & (ret_val.index <= GATE_END)])
    resid_val = target_val.loc[val_dates]
    mkt_val = market_return(val_panel).reindex(val_dates).fillna(0.0)

    styles = _style_signals(val_panel, val_dates)

    # PASS 1 — per candidate: leak check, V1 walk-forward book, book-aware selection
    # series. The cross-candidate quantities the DSR needs (effective trial count,
    # val-Sharpe dispersion) only exist after this pass, hence two passes.
    rows: dict[str, dict] = {}
    val_series: dict[str, np.ndarray] = {}
    pass1: dict[str, dict] = {}
    for f in factors:
        fid = f["id"]
        try:
            leak = check_factor_code(f["code"], val_panel)
            # П-23: гейты судят кандидата на вселенной оценивания, той же, на которой
            # считалась приспособленность; иначе IC и книга смотрят разные кросс-секции.
            F_val = apply_universe(_factor_wide(f["code"], val_panel).astype(float),
                                   val_panel)
            if book_layer == "topk":
                wf_val = topk_v1_book(F_val, val_panel,
                                      sim_start=GATE_START, sim_stop=GATE_END)
            else:
                wf_val = run_walkforward(val_panel, F_val, sim_start=GATE_START, sim_stop=GATE_END)
            sel = selection_series(wf_val.daily, mkt_val, book).reindex(val_dates).fillna(0.0)
            pass1[fid] = {"leak": leak, "wf": wf_val,
                          "F_val": F_val.reindex(columns=ret_val.columns).reindex(val_dates)}
            val_series[fid] = sel.values
        except Exception as exc:  # noqa: BLE001 - archived code is untrusted; record and skip
            rows[fid] = {"error": f"{type(exc).__name__}: {exc}", "admissible": False,
                         "leak_ok": False}
            print(f"  skip {fid[:8]}: {exc!r:.90}")

    # Value-level dedup: AST-different twins with (near-)identical signals survive the
    # structural filter but are one trial and one library slot. |corr| >= 0.995 on the
    # stacked V1 factor values; the earlier (higher archive fitness) twin is kept.
    kept_order = [f["id"] for f in factors if f["id"] in pass1]
    value_dups: dict[str, str] = {}
    for i, a in enumerate(kept_order):
        if a in value_dups:
            continue
        va = pass1[a]["F_val"].values.ravel()
        for b in kept_order[i + 1:]:
            if b in value_dups:
                continue
            vb = pass1[b]["F_val"].values.ravel()
            m = np.isfinite(va) & np.isfinite(vb)
            if m.sum() < 100:
                continue
            c = np.corrcoef(va[m], vb[m])[0, 1]
            if np.isfinite(c) and abs(c) >= 0.995:
                value_dups[b] = a
    for b, a in value_dups.items():
        print(f"  value-dedup: {b[:8]} ~ {a[:8]} (|corr|>=0.995)")
        pass1.pop(b, None)
        val_series.pop(b, None)

    # Honest multiplicity for the DSR: effective independent trials from the candidates'
    # V1 series correlation structure, and val-Sharpe dispersion across ALL candidates
    # (the archive-survivor sharpes from exp_meta are validity-truncated from below).
    per_bar_sharpes = []
    for fid in val_series:
        s = val_series[fid]
        sd = float(np.std(s, ddof=1))
        per_bar_sharpes.append(float(np.mean(s)) / sd if sd > 1e-12 else 0.0)
    if len(val_series) >= 2:
        n_eff = pool.effective_trials(np.column_stack(list(val_series.values())))
        if len(per_bar_sharpes) > 3:
            sr_var_trials = float(np.var(np.asarray(per_bar_sharpes), ddof=1))
        # Число корреляционных кластеров при отсечке 0.70 остаётся диагностикой
        # (representatives are re-picked by NW t after pass 2).
        _reps0, _ = pool.cluster_library(val_series, {fid: 0.0 for fid in val_series},
                                         corr_cut=0.70, max_clusters=10 ** 6)
        n_clusters_dsr = len(_reps0)
    else:
        n_eff = float(max(1, len(val_series)))
        n_clusters_dsr = len(val_series)
    # П-9: множественность считается по числу ИСПРОБОВАННЫХ программ, а не по числу
    # корреляционных кластеров среди выживших. Кластеры (95-131) занижали испытания на
    # порядок против фактических 679-2883 программ прогона; ожидаемый максимум Sharpe
    # растёт как sqrt(2 ln N), поэтому сдвиг умеренный, а сторона консервативная.
    n_trials_dsr = max(2, int(n_trials))
    print(f"multiplicity: {len(val_series)} candidates, {n_clusters_dsr} corr-clusters "
          f"(diagnostic); DSR/FDR n={n_trials_dsr} programs tried; "
          f"participation ratio {n_eff:.1f}; book={book}")

    # PASS 2 — gate battery per candidate on the V1 selection series.
    fwd_val = resid_val.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))

    # Deviation #10 level 2: the fit-span panel for the full FIT span (2014-2022) IC
    # stability. IC only — no walk-forward, so one factor eval per candidate.
    # Load train_val and cap at TRAIN_END so the fit series covers the whole FIT span
    # without leaking the gate window into this "fit" side of the disjoint-span
    # comparison; the last two bars are dropped for the same reason (П-7).
    fit_panel = load_panel("train_val", include_warmup=True)
    ret_fit = fit_panel["ret"].unstack("secid")
    target_fit = ic_target(ret_fit, fit_panel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars,
                           clean_mode=args.market)
    fit_dates = trim_window_tail(
        ret_fit.index[(ret_fit.index >= SIM_START) & (ret_fit.index <= TRAIN_END)])
    resid_fit = target_fit.loc[fit_dates]
    fwd_fit = resid_fit.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))
    ic_paths: dict[str, pd.Series] = {}
    for f in factors:
        fid = f["id"]
        if fid not in pass1:
            continue
        try:
            leak, wf_val, F_val = pass1[fid]["leak"], pass1[fid]["wf"], pass1[fid]["F_val"]
            rep = pool.factor_gate_report(
                F_val, resid_val, ls_returns=val_series[fid], n_trials=n_trials_dsr,
                style_signals=styles, horizon_bars=EVAL_PROTOCOL.horizon_bars,
                tstat_gate=args.tstat_gate, icir_upper=args.icir_upper,
                adf_alpha=args.adf_alpha, adf_pass_frac=args.adf_pass_frac,
                dsr_gate=args.dsr_gate, autocorr_gate=args.autocorr_gate,
                sr_var_trials=sr_var_trials, style_flag=args.style_flag,
                # Task 5: surfaced on the report so wf_relaxed can hard-gate them
                # (pool.gate_regime_admit); every other preset ignores them.
                block_pos_frac=wf_val.metrics.get("block_pos_frac"),
                worst_block_mdd=wf_val.metrics.get("worst_block_mdd"),
                # П-20: квантильный разброс на окне допуска идёт в отчёт рядом с полным
                # RankIC; вердикт требует совпадения знаков.
                quantile_spread=quantile_spread(F_val, fwd_val),
            )
            rep["leak_ok"] = bool(leak["ok"])
            rep["leak_static_findings"] = leak["static_findings"]
            rep["leak_replay"] = leak["replay"]
            rep["sharpe_val"] = float(wf_val.metrics["sharpe"])
            rep["calmar_val"] = float(wf_val.metrics["calmar"])
            rep["mdd_val"] = float(wf_val.metrics["max_drawdown"])
            rep["pnl_val"] = float(wf_val.metrics["net_pnl"])
            rep["sortino_val"] = float(wf_val.metrics.get("sortino", float("nan")))
            # П-13: карта метрик на ОБЕИХ книгах и на этом окне тоже. Приспособленность
            # остаётся на B1, но фактор, выигравший на ней, мог выиграть бетой, и без
            # рядом посчитанной бета-нейтральной книги это неразличимо.
            # Цена: около 3 секунд на кандидата против 0.5 у одной книги, то есть на
            # архиве в три тысячи кандидатов это часы. ALPHA_STAGE2_B2 переключает
            # объём: all (по умолчанию, буква П-13), admitted (вторая книга считается
            # только для прошедших допуск, то есть для будущей библиотеки) и off.
            if STAGE2_B2 == "all":
                rep.update(_b2_card(F_val, val_panel))
            rep["rank_icir_val"] = float(icir(F_val, fwd_val, method="spearman"))
            ics_val_s = ic_series(F_val, fwd_val, method="spearman")
            ic_paths[fid] = ics_val_s          # П-12: матрица для PBO по ряду IC
            rep["rank_ic_val"] = float(ics_val_s.mean())
            rep["criterion_val"] = rep[f"{crit}_val"]   # after every *_val is set
            # Deviation #10 level 2: IC sign consistency over fit+V1 anchored to the
            # V1 direction. A fit-span eval crash fails closed (empty fit series).
            try:
                F_fit = (apply_universe(_factor_wide(f["code"], fit_panel).astype(float),
                                        fit_panel)
                         .reindex(columns=ret_fit.columns).reindex(fit_dates))
                ics_fit_s = ic_series(F_fit, fwd_fit, method="spearman")
            except Exception as fit_exc:  # noqa: BLE001
                ics_fit_s = pd.Series(dtype=float)
                rep["ic_stability_full_error"] = f"{type(fit_exc).__name__}: {fit_exc}"
            rep.update(pool.cross_span_ic_stability(
                ics_fit_s, ics_val_s, min_year_frac=args.full_span_year_frac))
            # fitness-span diagnostics come from the archive metrics (the extra TRAIN
            # walk-forward per candidate bought nothing: DSR now lives on V1)
            am = f.get("metrics", {})
            rep["calmar_fit"] = float(am.get("calmar", float("nan")))
            rep["sharpe_fit"] = float(am.get("sharpe", float("nan")))
            # Cross-partition sanity (deviation #10): a candidate that LOST money on
            # the fit span is a regime bet on V1, however strong its V1 statistics
            # (observed: 269a3a21, V1 t_NW 4.27 over fit PnL -56%).
            rep["fit_consistency_pass"] = pool.fit_consistency_gate(
                am, min_calmar=args.fit_calmar_min)
            # Hard 20% full-path drawdown ceiling on the FIT-span fitness book
            # (user decision 2026-07-23); unconditional across gate regimes.
            rep["mdd_fit"] = float(am.get("mdd", float("nan")))
            rep["mdd_gate_pass"] = pool.mdd_gate(am, max_mdd=pool.ALPHA_MAX_MDD)
            # Regime-conditional hard gates: paper_strict/wf_relaxed harden stab9y;
            # wf_relaxed additionally requires the Task 5 block-consistency gate
            # (already folded into rep by factor_gate_report when the walk-forward's
            # block metrics were passed in above). One shared function so this
            # decision and its tests can never drift apart (see pool.gate_regime_admit).
            rep["blocks"] = [{"start": str(pd.Timestamp(b["start"]).date()),
                              "end": str(pd.Timestamp(b["end"]).date()),
                              "net_pnl": float(b["net_pnl"]), "mdd": float(b["mdd"])}
                             for b in getattr(wf_val, "blocks", []) or []]
            rep["admissible"] = pool.gate_regime_admit(
                rep, gates=args.gates, block_consistency=args.block_consistency)
            rows[fid] = rep
        except Exception as exc:  # noqa: BLE001
            rows[fid] = {"error": f"{type(exc).__name__}: {exc}", "admissible": False,
                         "leak_ok": False}
            print(f"  skip {fid[:8]}: {exc!r:.90}")

    # Множественность решающего критерия допуска (П-6, П-9, П-11б): Бенджамини-Хохберг по
    # ДВУСТОРОННИМ p-значениям NW, а m берётся по числу испробованных программ прогона, а
    # не по числу выживших элит. До критериев допуска доживают те, кого эволюция уже
    # отобрала, поэтому m по выжившим занижал поправку на порядок и BH оказывался мягче
    # фиксированного порога t. paper_strict вместо этого держит константу HLZ 3.0.
    if args.gates in ("research_relaxed", "ensemble", "wf_relaxed"):
        pvals = {fid: r["ic_pval_nw"] for fid, r in rows.items()
                 if not r.get("error") and "ic_pval_nw" in r}
        fdr_keep = pool.bh_fdr(pvals, q=args.fdr_q, m=n_trials_dsr)
        for fid, r in rows.items():
            r["fdr_pass"] = fid in fdr_keep
            if r.get("admissible") and fid not in fdr_keep:
                r["admissible"] = False

    # Pool-level PBO (CSCV) on cluster MEDOIDS: with near-clone columns the in-sample
    # argmax's out-of-sample rank is held up mechanically by its family, so the full
    # matrix understates selection risk. One representative per correlation cluster
    # (cut 0.70, by NW t) is the honest column set; the full-matrix value is reported
    # alongside for continuity.
    #
    # П-12: в CSCV подаётся та величина, по которой идёт argmax отбора, то есть ряд IC
    # (блок оценивается средним IC), а не доходность книги. Доходность книги на 96%
    # состоит из рыночной компоненты, её колонки почти коллинеарны, и ранг лучшего
    # держится механически, что смещает PBO вниз. Значение на доходностях книги остаётся
    # отдельным полем отчёта.
    pool_pbo = pool_pbo_full = pool_pbo_returns = float("nan")
    n_clusters = 0
    if len(val_series) >= 2:
        t_scores = {fid: rows.get(fid, {}).get("ic_tstat_nw", -1e18) for fid in val_series}
        medoids, cluster_assign = pool.cluster_library(
            val_series, t_scores, corr_cut=0.70, max_clusters=10 ** 6)
        n_clusters = len(medoids)
        for fid, r in rows.items():
            if fid in cluster_assign:
                r["corr_cluster"] = cluster_assign[fid]

        ic_mat = pd.DataFrame({fid: s for fid, s in ic_paths.items()}).dropna(how="any")
        if ic_mat.shape[1] >= 2 and len(ic_mat) >= 40:
            pool_pbo_full = float(pool.pbo_cscv(ic_mat.values, n_blocks=16, metric="mean"))
            med_cols = [m for m in medoids if m in ic_mat.columns]
            pool_pbo = (float(pool.pbo_cscv(ic_mat[med_cols].values, n_blocks=16,
                                            metric="mean"))
                        if len(med_cols) >= 2 else pool_pbo_full)
        # прежняя величина на доходностях книги: поле отчёта, не критерий
        mat_full = np.column_stack([val_series[k] for k in sorted(val_series)])
        pool_pbo_returns = float(pool.pbo_cscv(mat_full, n_blocks=16))
    pbo_pass = bool(pool_pbo < 0.5) if np.isfinite(pool_pbo) else False

    hard_admitted = [fid for fid, r in rows.items() if r.get("admissible")]
    mode = "strict" if args.strict else "soft"
    admitted = hard_admitted
    if args.gates == "paper_strict" and not pbo_pass:
        # in the verbatim reporting regime an overfit pool fails wholesale
        print(f"PAPER_STRICT: pool PBO {pool_pbo:.2f} >= 0.5 — admitting nothing.")
        admitted = []
        mode = "strict-pbo-fail"
    elif not hard_admitted and not args.strict:
        if args.allow_fallback:
            # П-8: запасное правило сортирует по МОДУЛЮ t (знак фактора выбирается по
            # данным, П-6), а фильтр держит только безусловные условия: диагностические
            # величины (autocorr, fit-consistency, ICIR-tripwire) в него не входят.
            clean_rows = [(fid, r) for fid, r in rows.items()
                          if r.get("leak_ok") and not r.get("error")]
            # --block-consistency survives the fallback. Without this the fallback took the
            # top-N by t-stat regardless of per-window stability, so a run launched with
            # run_alpha.sh --walkforward silently admitted candidates the gate had already
            # marked failed (observed on exp_20: fd727880 at 0.89/0.40 was admitted with the
            # ceiling at 0.35). The fallback still guarantees a non-empty library; it just
            # draws from candidates that hold up across the test windows.
            if args.block_consistency:
                stable_rows = [kv for kv in clean_rows
                               if kv[1].get("block_consistency_pass", False)]
                dropped = len(clean_rows) - len(stable_rows)
                clean_rows = stable_rows
                if dropped:
                    print(f"--block-consistency: fallback pool trimmed by {dropped} "
                          f"candidate(s) that fail the per-window stability gate.")
            clean_rows.sort(key=lambda kv: abs(kv[1].get("ic_tstat_nw", 0.0)), reverse=True)
            admitted = [fid for fid, _ in clean_rows[:args.fallback_top]]
            mode = "soft-fallback"
            print(f"WARNING: no candidate clears the hard gates; --allow-fallback given — "
                  f"taking top {len(admitted)} leak-clean by |NW t-stat|"
                  f"{' among per-window-stable candidates' if args.block_consistency else ''}.")
        else:
            print("no candidate clears the hard gates and --allow-fallback is not set: "
                  "admitting nothing (pre-registered discipline).")

    if STAGE2_B2 == "admitted" and admitted:
        # Вторая книга считается для тех, кто пойдёт в библиотеку: карта метрик вердикта
        # получает обе книги, а часы счёта не тратятся на отсеянных (П-13, объём работы).
        print(f"B2: считаю бета-нейтральную книгу для {len(admitted)} допущенных")
        for fid in admitted:
            if fid in pass1:
                rows[fid].update(_b2_card(pass1[fid]["F_val"], val_panel))

    out_dir = EXPERIMENTS / f"exp_{args.exp}"
    report = {
        "params": {k: getattr(args, k.replace("-", "_")) for k in
                   ("tstat_gate", "adf_alpha", "adf_pass_frac", "dsr_gate", "autocorr_gate",
                    "icir_upper", "fdr_q", "fit_calmar_min", "full_span_year_frac",
                    "style_flag", "strict")} | {
            "criterion": crit, "book": book,
            "selection_span": f"{val_dates[0].date()}..{val_dates[-1].date()} "
                              f"(окно допуска, П-7)",
            # Leak-audit M2 (2026-07-09): the selection window is a DEVELOPMENT window,
            # not virgin data — the evolution prompt carries distilled outcomes of prior
            # experiments' gates on overlapping years (task_description DEPRECATED/
            # EVIDENCE), and this multiplicity is invisible to the FDR/DSR counts here.
            # The only claim-bearing evidentiary window is the locked 2024+ holdout.
            "selection_span_status": "development window (prompt carries prior-run "
                                     "meta-knowledge); evidentiary window = holdout 2024+",
            "n_trials_archive": n_trials, "n_eff": n_eff, "n_trials_dsr": n_trials_dsr,
            "sr_var_trials": sr_var_trials,
            "market_clean": "resid" if clean else "noresid",
            "protocol": EVAL_PROTOCOL.fingerprint()},
        "value_duplicates": value_dups, "n_corr_clusters": n_clusters,
        "pool_pbo": pool_pbo, "pool_pbo_full": pool_pbo_full, "pool_pbo_pass": pbo_pass,
        # П-12: pool_pbo/pool_pbo_full считаются по рядам IC (величина отбора);
        # pool_pbo_returns это прежнее значение по доходностям книги, поле отчёта
        "pool_pbo_series": "ic", "pool_pbo_returns": pool_pbo_returns,
        "b2_scope": STAGE2_B2,
        "mode": mode, "gates": args.gates, "admitted": admitted, "hard_admitted": hard_admitted,
        "thresholds": {"tstat": args.tstat_gate, "dsr": args.dsr_gate,
                       "adf_pass_frac": args.adf_pass_frac, "autocorr": args.autocorr_gate,
                       "fit_calmar_min": args.fit_calmar_min,
                       "full_span_year_frac": args.full_span_year_frac,
                       # Task 5: always stamped for traceability; only wf_relaxed folds
                       # block_pos_frac into admissible (pool.gate_regime_admit).
                       "block_pos_min": pool.ALPHA_BLOCK_POS_MIN,
                       # П-10: потолок просадки блока больше не применяется, величина
                       # остаётся в отчёте как диагностика; число приводится для
                       # сопоставимости со старыми отчётами
                       "worst_block_mdd_max_diagnostic": pool.ALPHA_WORST_BLOCK_MDD,
                       # П-9: выведено из конъюнкции в диагностику
                       "diagnostic_only": ["deflated_sharpe", "rank_autocorr",
                                           "icir_band", "fit_consistency", "mdd_gate",
                                           "worst_block_mdd", "adf"],
                       # Window geometry the block metrics were split on, and whether
                       # they were a hard gate. Without these a report row cannot be
                       # reproduced: the same factor passes at 60-bar windows and fails
                       # at 30-bar ones.
                       "wf_test_bars": tzwf.MINITEST, "wf_step_bars": tzwf.STEP,
                       "wf_lookback_bars": tzwf._LOOKBACK,
                       "block_consistency_hard": bool(
                           args.block_consistency or args.gates == "wf_relaxed")},
        "structural_duplicates": dup_records,
        "factors": rows,
    }
    if book_layer != "tz":  # stamped only off-default: legacy reports stay byte-identical
        report["params"]["stage2_book"] = book_layer
    (out_dir / "stage2_report.json").write_text(json.dumps(report, indent=2, default=float))

    if args.gates == "paper_strict":
        banner = "PAPER_STRICT (Table-4 verbatim)"
    elif args.gates == "wf_relaxed":
        banner = "WF_RELAXED (loose multiplicity, hard stab9y + block-consistency)"
    elif args.gates == "ensemble":
        banner = "ENSEMBLE (thresholds for library/ensemble members, NOT standalone deployables)"
    else:
        banner = "RESEARCH_RELAXED — exploration thresholds, NOT the report-literal gates"
    lines = [f"# Stage 2 report: exp_{args.exp}", "",
             f"- **GATE REGIME: {banner}** "
             f"(допуск: |t_NW|>={args.tstat_gate} двусторонний [П-6] + BH FDR q<={args.fdr_q} "
             f"по m={n_trials_dsr} программам [П-9/П-11] + IC-stability без годового "
             f"компонента [П-11] + stab9y>={args.full_span_year_frac} жёстко [П-6])",
             f"- диагностика, из конъюнкции выведено (П-9): DSR>={args.dsr_gate}, "
             f"autocorr>={args.autocorr_gate}, ICIR-tripwire, "
             f"fit-calmar>{args.fit_calmar_min}, mdd<={pool.ALPHA_MAX_MDD}, "
             f"worst_block_mdd (П-10), ADF",
             f"- block-consistency (Task 5, hard under "
             f"{'wf_relaxed + --block-consistency' if args.block_consistency else 'wf_relaxed only'}): "
             f"block_pos_frac>={pool.ALPHA_BLOCK_POS_MIN}; worst_block_mdd диагностика "
             f"(П-10); test window {tzwf.MINITEST} bars, step {tzwf.STEP}",
             f"- book: {book}; окно допуска {val_dates[0].date()}..{val_dates[-1].date()} "
             f"(один статистический отбор; гонки комбайнера нет, П-7/П-21)",
             f"- candidates: {len(rows)}; programs tried (m для DSR/FDR): {n_trials_dsr}; "
             f"corr-clusters: {n_clusters_dsr} (диагностика); "
             f"participation ratio: {n_eff:.1f}; criterion: {crit}",
             f"- pool PBO по рядам IC (CSCV, {n_clusters} cluster medoids): {pool_pbo:.3f} "
             f"({'pass' if pbo_pass else 'FAIL'} < 0.5); full-matrix: {pool_pbo_full:.3f}; "
             f"по доходностям книги (поле отчёта, П-12): {pool_pbo_returns:.3f}",
             f"- mode: {mode}; admitted: {len(admitted)}", "",]
    if book_layer != "tz":
        # index 5, not 4: Task 5 inserted a fixed block-consistency bullet ahead of
        # "book: ..." (now at index 4), shifting every later fixed line down by one.
        lines.insert(5, f"- stage2 V1 book layer: {book_layer} (top-k/drop-1 one-pass "
                        f"simulator; audit 2026-07-17 item 1)")
    lines += [
             f"| id | leak | t_NW(v1) | знак | top-uni | fit_cal | stab | stab9y | DSR(v1) | autocorr | style | wf_blocks | {crit}(v1) | admissible |",
             "|----|------|----------|------|---------|---------|------|--------|---------|----------|-------|-----------|------------|------------|"]
    for fid, r in sorted(rows.items(),
                         key=lambda kv: abs(kv[1].get("ic_tstat_nw", 0.0)), reverse=True):
        if r.get("error"):
            lines.append(f"| {fid[:8]} | ERR | {r['error'][:60]} | | | | | | | | | | | no |")
            continue
        style_flags = [k.replace("style_overlap_", "") for k, v in r.items()
                       if k.startswith("style_overlap_") and v]
        fit_cell = f"{r['calmar_fit']:+.2f}" if np.isfinite(r.get("calmar_fit", float("nan"))) else "n/a"
        if not r.get("fit_consistency_pass"):
            fit_cell += " FAIL"
        yf = r.get("ic_year_sign_frac_full", float("nan"))
        stab9 = f"{yf:.2f}" if np.isfinite(yf) else "n/a"
        if not r.get("stability_full_pass"):
            stab9 += "!"
        bpf = r.get("block_pos_frac", float("nan"))
        wbm = r.get("worst_block_mdd", float("nan"))
        try:
            blocks_cell = f"{float(bpf):.2f}/{float(wbm):.2f}"
        except (TypeError, ValueError):
            blocks_cell = "n/a"
        if not r.get("block_consistency_pass"):
            blocks_cell += "!"
        # П-20: знак фактора и торгуемый хвост рядом с t; восклицательный знак означает,
        # что знак полного RankIC и знак квантильного разброса разошлись, то есть
        # ранжирование работает вне торгуемой зоны.
        sign_cell = "+" if r.get("ic_sign", 1.0) >= 0 else "-"
        tail = r.get("top_minus_universe", float("nan"))
        tail_cell = f"{tail:+.5f}" if np.isfinite(tail) else "n/a"
        if not r.get("sign_agreement_pass", True):
            tail_cell += "!"
        lines.append(
            f"| {fid[:8]} | {'ok' if r['leak_ok'] else 'LEAK'} | {r['ic_tstat_nw']:+.2f} | "
            f"{sign_cell} | {tail_cell} | "
            f"{fit_cell} | "
            f"{'ok' if r.get('stability_pass') else 'no'} | {stab9} | {r['deflated_sharpe']:.2f} | "
            f"{r['rank_autocorr']:.3f} | {','.join(style_flags) or '-'} | {blocks_cell} | "
            f"{r['criterion_val']:+.3f} | {'YES' if fid in admitted else 'no'} |")
    (out_dir / "stage2_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    print(f"\nwrote {out_dir}/stage2_report.json and .md; admitted {len(admitted)} factors")


if __name__ == "__main__":
    main()
