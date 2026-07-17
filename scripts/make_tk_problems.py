#!/usr/bin/env python3
"""Build the two phase-5 experiment problem snapshots (exp_15 / exp_16).

Creates src/alpha_factors_tk_martin/ and src/alpha_factors_tk_ulcer/ following the
repo's snapshot precedent (alpha_factors_exp13/exp14): full copies of the
src/alpha_factors problem contract with
  - initial_programs/ = the 158 Alpha158 pool seeds (src/seed_pools/alpha158),
  - an embedded seed_pools/ops.py so the sandbox (python_path = problem.dir)
    resolves the seeds' `from seed_pools.ops import ...`,
  - validate.py extended with the additive TK fitness branch
    (ALPHA_FITNESS_METRIC = tk_martin | tk_pnl_ulcer, top-k/drop-n book of
    factor_portfolio.topk_sim instead of the ТЗ walk-forward),
  - task_description.txt FITNESS section rewritten per experiment,
  - metrics.yaml fitness description updated + tk_* metric specs appended.

src/alpha_factors itself stays byte-identical (exp11/12 comparability).
Rerunnable: wipes and rebuilds both snapshot dirs.
"""
from __future__ import annotations

import argparse
import json
import py_compile
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "alpha_factors"
POOL = REPO / "src" / "seed_pools" / "alpha158"
OPS = REPO / "src" / "seed_pools" / "ops.py"

TK_CONSTANTS = '''
# --- Phase-5 TK contour (exp_15/exp_16): long-only top-k/drop-n book fitnesses ---
# tk_martin: Martin ratio (CAGR - RUONIA CAGR)/Ulcer of the top-10/drop-1 book.
# tk_pnl_ulcer: net_pnl - lambda * Ulcer of the same book (lambda: ALPHA_ULCER_LAMBDA).
TK_MODE = FITNESS_METRIC in ("tk_martin", "tk_pnl_ulcer")
TK_ULCER_LAMBDA = float(os.environ.get("ALPHA_ULCER_LAMBDA", "1.0"))
TK_TOPK = int(os.environ.get("ALPHA_TK_TOPK", "10"))
TK_NDROP = int(os.environ.get("ALPHA_TK_NDROP", "1"))
TK_FEE = float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 10000.0
'''

WF_OLD = '''        wf = run_walkforward(panel, factor, sim_start=SIM_START)
        m = wf.metrics
        sharpe = float(m["sharpe"])
        calmar = float(m["calmar"])
        net = wf.daily["ret"].fillna(0.0)
'''

WF_NEW = '''        if TK_MODE:
            # Phase-5 contour: one-pass long-only top-k/drop-n book (qlib
            # TopkDropoutStrategy mechanics, 3bp both sides, no cash yield).
            # No walk-forward: the book has no tunable strategy layer.
            tk = simulate_topk_dropout(factor, panel, k=TK_TOPK, n_drop=TK_NDROP,
                                       fee=TK_FEE, sim_start=SIM_START)
            m = tk
            sharpe = float(m["sharpe"])
            calmar = float(m["calmar"])
            net = m["net"].fillna(0.0)
        else:
            wf = run_walkforward(panel, factor, sim_start=SIM_START)
            m = wf.metrics
            sharpe = float(m["sharpe"])
            calmar = float(m["calmar"])
            net = wf.daily["ret"].fillna(0.0)
'''

OUT_ANCHOR = '''            "style_max_corr": _style_max_corr(factor, panel, ret_wide),
        }
'''

OUT_EXTRA = '''            "style_max_corr": _style_max_corr(factor, panel, ret_wide),
        }
        if TK_MODE:
            out["tk_martin"] = float(m["martin"])
            out["tk_ulcer"] = float(m["ulcer"])
            out["tk_cagr"] = float(m["cagr"])
            out["tk_ruonia_cagr"] = float(m["ruonia_cagr"])
            out["tk_turnover_ann"] = float(m["turnover_ann"])
            out["tk_swaps"] = float(m["swaps"])
'''

FIT_OLD = '''        if FITNESS_METRIC in ("ricir", "martin"):
            out["fitness"] = float(fitness_pre)
'''

FIT_NEW = '''        if FITNESS_METRIC == "tk_martin":
            out["fitness"] = float(m["martin"])
        elif FITNESS_METRIC == "tk_pnl_ulcer":
            out["fitness"] = float(m["net_pnl"] - TK_ULCER_LAMBDA * m["ulcer"])
        elif FITNESS_METRIC in ("ricir", "martin"):
            out["fitness"] = float(fitness_pre)
'''

HELPER_EXT = '''

# --- Phase-5 snapshot extension (not present in src/alpha_factors/helper.py) ---
# Re-export the seed-pool statistical ops so candidates may import them via
# `from helper import ...`, the canonical import path the task description
# documents. Backed by the embedded seed_pools/ops.py copy in this problem dir.
from seed_pools.ops import (COVARIANCE, SIGNEDPOWER, PRODUCT, SLOPE_T, RSQUARE_T,
                            RESI_T, QUANTILE, GREATER, LESS, IMAX, IMIN, SMA_CN,
                            WMA_CN, COUNT, SUMIF, HIGHDAY, LOWDAY, REGRESI)
__all__ += ["COVARIANCE", "SIGNEDPOWER", "PRODUCT", "SLOPE_T", "RSQUARE_T",
            "RESI_T", "QUANTILE", "GREATER", "LESS", "IMAX", "IMIN", "SMA_CN",
            "WMA_CN", "COUNT", "SUMIF", "HIGHDAY", "LOWDAY", "REGRESI"]
'''

HELPERS_LINE_OLD = "  elementwise:               SIGN, LOG\n"
HELPERS_LINE_NEW = ("  elementwise:               SIGN, LOG\n"
                    "  pool ops (same import):    COVARIANCE, SIGNEDPOWER, PRODUCT, SLOPE_T (rolling OLS slope), RSQUARE_T,\n"
                    "                             RESI_T, QUANTILE, GREATER, LESS, IMAX, IMIN, SMA_CN, WMA_CN, COUNT,\n"
                    "                             SUMIF, HIGHDAY, LOWDAY, REGRESI\n")

BOOK_TEXT = '''Mechanics of the book (qlib TopkDropoutStrategy): every bar the listed names are ranked
by your factor (universe of 50 MOEX stocks; 32 listed on the fit window); the book always
holds the 10 best, and per bar at most ONE swap happens --
the worst-scored held name (once it leaves the combined top-10) is sold and the best
not-held name is bought with the freed cash. Capital enters a position in an EQUAL share
at buy time and then drifts with prices (no daily re-equalisation). Each trade side pays
3 bp; idle cash earns NOTHING (no RUONIA parking), so staying invested in genuinely
strong names is the only source of return. Dividends accrue x0.87. Execution is T+1: the
weight decided on bar t fills at the t+1 close and first earns the t+1->t+2 return -- a
signal that dies within a day earns nothing. The Ulcer index is the root-mean-square
drawdown of the equity path: DEEP or LONG underwater stretches are punished
quadratically, so high return delivered through SHALLOW, SHORT drawdowns wins. Turnover
is structurally capped (<= 1 swap per bar, ~10-bar average holding), so fitness rewards
RANKING QUALITY and drawdown discipline, not trading tricks.
The full metric card (tk_martin, tk_ulcer, tk_cagr, plus the book's net_pnl / sharpe /
calmar / mdd and the decay/turnover axes) is reported per candidate.
'''

FITNESS_MARTIN = ('Primary key is `fitness` = the MARTIN RATIO of a long-only top-10 book driven by your\n'
                  'ranking: (annualized book return - annualized RUONIA) / Ulcer index over the whole\n'
                  'fitness span. Beating the RUONIA cash rate through shallow drawdowns is the goal.\n'
                  + BOOK_TEXT)

FITNESS_ULCER = ('Primary key is `fitness` = net_pnl - {lam} * UlcerIndex of a long-only top-10 book\n'
                 'driven by your ranking: the total compounded net return over the fitness span minus a\n'
                 'LIGHT quadratic drawdown penalty (lambda = {lam} was calibrated on the 158 seed factors\n'
                 'so the median penalty is ~20-30% of the median pnl: pnl dominates, drawdowns tiebreak).\n'
                 + BOOK_TEXT)

METRICS_FIT_MARTIN = ('"Primary fitness (tk_martin): Martin ratio of the long-only top-10/drop-1 daily book '
                      '-- (annualized return - annualized RUONIA)/Ulcer index; 3bp per trade side, no cash '
                      'yield, T+1 fills. High return through SHALLOW, SHORT drawdowns wins."')

METRICS_FIT_ULCER = ('"Primary fitness (tk_pnl_ulcer): net_pnl - lambda*Ulcer of the long-only top-10/drop-1 '
                     'daily book (lambda={lam}, light penalty: pnl dominates, drawdown depth/length tiebreaks); '
                     '3bp per trade side, no cash yield, T+1 fills."')

TK_METRIC_SPECS = '''  tk_martin:
    description: "Martin ratio of the top-10/drop-1 book: (CAGR - RUONIA CAGR) / Ulcer index"
    decimals: 3
    is_primary: false
    higher_is_better: true
    lower_bound: -50.0
    upper_bound: 50.0
    include_in_prompts: true
    significant_change: 0.05
    sentinel_value: -100.0
  tk_ulcer:
    description: "Ulcer index of the book equity path (RMS drawdown, return fraction): lower = shallower/shorter drawdowns"
    decimals: 4
    is_primary: false
    higher_is_better: false
    lower_bound: 0.0
    upper_bound: 1.0
    include_in_prompts: true
  tk_cagr:
    description: "Annualized compounded return of the top-10/drop-1 book (fraction)"
    decimals: 4
    is_primary: false
    higher_is_better: true
    lower_bound: -1.0
    upper_bound: 10.0
    include_in_prompts: true
  tk_turnover_ann:
    description: "Annualized traded notional of the book (fraction of equity per year; hard-capped by the 1-swap/day rule)"
    decimals: 2
    is_primary: false
    higher_is_better: false
    lower_bound: 0.0
    upper_bound: 100.0
    include_in_prompts: true
'''


def build(dst_name: str, fitness_text: str, metrics_fit_desc: str) -> Path:
    dst = REPO / "src" / dst_name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns(
        "initial_programs", "__pycache__", ".ipynb_checkpoints", "*.pyc"))

    # seeds: the whole validated Alpha158 pool
    seeds_dst = dst / "initial_programs"
    seeds_dst.mkdir()
    index = json.loads((POOL / "index.json").read_text())
    for fname in index["files"]:
        shutil.copy2(POOL / fname, seeds_dst / fname)

    # embedded ops so the sandbox resolves `from seed_pools.ops import ...`
    sp = dst / "seed_pools"
    sp.mkdir()
    shutil.copy2(OPS, sp / "ops.py")
    (sp / "__init__.py").write_text('"""Embedded copy of seed_pools (ops only) for the candidate sandbox."""\n')

    # helper: re-export the ops under the documented `from helper import ...` path
    with (dst / "helper.py").open("a") as fh:
        fh.write(HELPER_EXT)

    # validate.py: additive TK branch
    v = (dst / "validate.py").read_text()
    anchor = "FITNESS_METRIC = _FITNESS_ALIASES.get(FITNESS_METRIC, FITNESS_METRIC)\n"
    assert anchor in v, "alias anchor missing"
    v = v.replace(anchor, anchor + TK_CONSTANTS, 1)
    imp = "from foundation.tz_walkforward import run_walkforward\n"
    assert imp in v
    v = v.replace(imp, imp + "from factor_portfolio.topk_sim import simulate_topk_dropout\n", 1)
    assert WF_OLD in v, "walk-forward block drifted"
    v = v.replace(WF_OLD, WF_NEW, 1)
    assert OUT_ANCHOR in v, "out-dict anchor drifted"
    v = v.replace(OUT_ANCHOR, OUT_EXTRA, 1)
    assert FIT_OLD in v, "fitness dispatch anchor drifted"
    v = v.replace(FIT_OLD, FIT_NEW, 1)
    (dst / "validate.py").write_text(v)
    py_compile.compile(str(dst / "validate.py"), doraise=True)

    # task_description.txt: swap the fitness-mechanics paragraphs, keep selection/
    # DEPRECATED/DIVERSITY/EVIDENCE guidance untouched
    t = (dst / "task_description.txt").read_text()
    m = re.search(r"(?ms)^FITNESS\n(.*?)(?=^Selection later applies)", t)
    assert m, "FITNESS section anchor drifted"
    t = t[:m.start(1)] + fitness_text + t[m.end(1):]
    assert HELPERS_LINE_OLD in t
    t = t.replace(HELPERS_LINE_OLD, HELPERS_LINE_NEW, 1)
    (dst / "task_description.txt").write_text(t)

    # metrics.yaml: fitness description + tk_* specs
    y = (dst / "metrics.yaml").read_text()
    y = re.sub(r'(?m)^(  fitness:\n    description: ).*$',
               lambda mo: mo.group(1) + metrics_fit_desc, y, count=1)
    assert "tk_martin:" not in y
    y = y.rstrip("\n") + "\n" + TK_METRIC_SPECS
    (dst / "metrics.yaml").write_text(y)

    n_seeds = len(list(seeds_dst.glob("*.py")))
    assert n_seeds == 158, f"{n_seeds} seeds copied"
    return dst


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ulcer-lambda", default="LAMBDA_TBD",
                    help="calibrated lambda, printed into exp_16 task_description/metrics")
    args = ap.parse_args()
    lam = args.ulcer_lambda

    d1 = build("alpha_factors_tk_martin", FITNESS_MARTIN, METRICS_FIT_MARTIN)
    d2 = build("alpha_factors_tk_ulcer", FITNESS_ULCER.format(lam=lam),
               METRICS_FIT_ULCER.format(lam=lam))
    print(f"OK: {d1.name}, {d2.name} (158 seeds each, ops embedded, validate TK branch compiled)")


if __name__ == "__main__":
    sys.exit(main())
