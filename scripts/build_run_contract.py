#!/usr/bin/env python3
"""Assemble one run's problem directory from src/alpha_factors plus a seed pool.

This replaces the per-experiment snapshot directories (src/alpha_factors_exp17|18|19,
src/alpha_factors_tk_martin, src/alpha_factors_tk_ulcer). Those carried no information
beyond "which fitness", and their helper.py symlink pointed at a file that does NOT
re-export the seed-pool operators the task description tells the LLM to import, which
produced 212-259 `ImportError: cannot import name 'SIGNEDPOWER'/'RSQUARE_T'/... from
'helper'` per run on exp_17/18/19.

src/alpha_factors stays the single source of truth: validate.py and context.py are copied
and their sha256 verified against it, and every anchor the build depends on (the
_VALID_FITNESS set, the FITNESS section, the HELPERS line, the tk dispatch) is asserted by
name, so a drifted source fails the build instead of silently becoming the contract a
50-epoch run is scored under. The built directory carries:

  initial_programs -> relative symlink into src/seed_pools/<pool> (no seed file is copied),
  context.py, validate.py     byte-identical copies of the source,
  helper.py                   source helper plus the 18 pool-operator re-exports,
  seed_pools/ops.py           embedded so the sandbox (python_path = problem.dir) resolves
                              the seeds' `from seed_pools.ops import ...`,
  task_description.txt        source prose with the FITNESS section of the chosen metric,
  metrics.yaml                source card with the chosen fitness description (+ the four
                              tk_* specs when the fitness is tk_*),
  BUILD_INFO.json             fitness, pool, seed count, lambda, source, sha256 of the copies.

Rerunnable: the output directory is wiped before every build, so no stale file survives.

Usage:
  .venv/bin/python scripts/build_run_contract.py --fitness rank_ic --seeds alpha_448 \
      --out src/alpha_factors_run/exp20
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import py_compile
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_SRC = REPO / "src" / "alpha_factors"
POOLS_DIR = REPO / "src" / "seed_pools"
OPS = POOLS_DIR / "ops.py"
DEFAULT_OUT = REPO / "src" / "alpha_factors_run" / "default"
DEFAULT_ULCER_LAMBDA = 12.4  # validate.py:70 (ALPHA_ULCER_LAMBDA default)

# Appended to the source helper.py (verbatim from scripts/make_tk_problems.py:97-109,
# only the first comment line retargeted at this builder).
HELPER_EXT = '''

# --- Appended by scripts/build_run_contract.py (absent from src/alpha_factors/helper.py) ---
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

# The 18 operators HELPER_EXT re-exports; the unit test imports the built helper and
# checks every one of them resolves.
POOL_OPS = ("COVARIANCE", "SIGNEDPOWER", "PRODUCT", "SLOPE_T", "RSQUARE_T", "RESI_T",
            "QUANTILE", "GREATER", "LESS", "IMAX", "IMIN", "SMA_CN", "WMA_CN", "COUNT",
            "SUMIF", "HIGHDAY", "LOWDAY", "REGRESI")

HELPERS_LINE_OLD = "  elementwise:               SIGN, LOG\n"
HELPERS_LINE_NEW = ("  elementwise:               SIGN, LOG\n"
                    "  pool ops (same import):    COVARIANCE, SIGNEDPOWER, PRODUCT, SLOPE_T (rolling OLS slope), RSQUARE_T,\n"
                    "                             RESI_T, QUANTILE, GREATER, LESS, IMAX, IMIN, SMA_CN, WMA_CN, COUNT,\n"
                    "                             SUMIF, HIGHDAY, LOWDAY, REGRESI\n")

# --- fitness prose -----------------------------------------------------------------
# One FITNESS section per key of validate.py's _VALID_FITNESS. Where production text
# exists it is lifted verbatim: ricir from src/alpha_factors/task_description.txt (so
# --fitness ricir is an identity transform), rank_ic from src/alpha_factors_exp19,
# tk_pnl_ulcer from src/alpha_factors_exp17, tk_martin from scripts/make_tk_problems.py.

FITNESS_RICIR = '''Primary key is `fitness` = annualized RECENCY-WEIGHTED RankICIR minus a turnover penalty.
Mechanics: every bar the cross-sectional Spearman correlation (RankIC) between your factor
and the beta-residual return of bar t+2 is computed; the daily ICs are averaged with
exponential recency weights (half-life 252 bars: the last year dominates, 2014 barely
counts), divided by their weighted std and annualized (x sqrt(252)). From that skill score
the harness subtracts 0.005 x the annual gross turnover of the book built from your
ranking: a ranking that reshuffles daily burns ~0.3-0.6 of fitness, a slow one (rank
autocorrelation >= 0.9) loses ~0.05. Fitness is measured on data THROUGH 2021 with the
recent regime weighted most; admission is decided later on UNSEEN 2022-2023. A factor
tuned to one old episode scores nothing where it matters.

The book your ranking drives is dollar-neutral and CONTINUOUS: names ranked in the top
20% of the cross-section are held long, the bottom 20% short, weight proportional to rank
confidence (w_i = s_i / sum|s_j|, gross 1x, per-name cap 20%), the middle 60% abstains.
BOTH tails pay: the worst-ranked names must genuinely underperform, not merely be "less
good". Shorts pay RUONIA + 2%/yr carry on the short's market value and the FULL dividend
on the ex-date (longs receive dividends x0.87): slow signals survive the carry, fast ones
do not. Execution follows the ТЗ: the weight decided on bar t is filled at the t+1 price,
so the first bar the book earns is t+2 -- a signal that dies within a day earns nothing.
The full metric card (rank_icir_recency, signal_turnover_ann, plus the walk-forward book's
net_pnl / sharpe / calmar / mdd and the decay/turnover axes) is reported per candidate.
'''

FITNESS_RANK_IC = '''Primary key `fitness` = the mean out-of-sample RankIC of your factor (scaled x100). RankIC
on a bar is the cross-sectional Spearman correlation between your factor and the T+2 forward
BETA-RESIDUAL return: decide on bar t, fill at the t+1 close, earn the t+1->t+2 return,
residualized against IMOEX with a 250-bar rolling beta (you are graded on stock-specific
skill, not index exposure). Fitness is the average of that daily RankIC over the span, so
a factor that orders the cross-section correctly EVERY bar wins. Because the ordering is
what is scored, a monotone factor (quantile spread wide, both tails informative) beats one
that only separates the extreme top. The library later ranks admitted factors by this same
out-of-sample RankIC.
'''

FITNESS_TK_ULCER = '''Primary key `fitness` = net_pnl - {lam} * UlcerIndex of a long-only top-10 book driven by
your ranking, measured on the WALK-FORWARD out-of-sample test windows: parameters are
tuned on the past (70-bar train + 30-bar val), then the book is run FORWARD on the next
30-bar block, and those out-of-sample blocks are stitched into one equity path over
2014-2021. net_pnl is the compounded net return of that stitched OOS path; the Ulcer index
is the root-mean-square drawdown of it. lambda = {lam} makes the drawdown penalty a LIGHT
tiebreak (~20-30% of the median pnl): return dominates, drawdown discipline breaks ties.
Book mechanics (qlib TopkDropoutStrategy): each bar the names are ranked by your factor;
the book holds the 10 best and per bar makes at most ONE swap (sell the worst held once it
leaves the top-10, buy the best not-held). Capital enters an EQUAL share at buy time and
drifts with prices. Each trade side pays 3 bp; idle cash earns NOTHING, so staying
invested in genuinely strong names is the only return source. Dividends accrue x0.87.
Execution is T+1: the weight decided on bar t fills at the t+1 close and first earns the
t+1->t+2 return; a signal that dies within a day earns nothing. Turnover is structurally
capped (<= 1 swap/bar, ~10-bar holding), so fitness rewards RANKING QUALITY and drawdown
discipline, not trading tricks. The library later ranks admitted factors by this same
walk-forward OOS book fitness.
'''

# make_tk_problems.py:117-138, verbatim.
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

FITNESS_TK_MARTIN = ('Primary key is `fitness` = the MARTIN RATIO of a long-only top-10 book driven by your\n'
                     'ranking: (annualized book return - annualized RUONIA) / Ulcer index over the whole\n'
                     'fitness span. Beating the RUONIA cash rate through shallow drawdowns is the goal.\n'
                     + BOOK_TEXT)

# The five metrics read straight off the ТЗ walk-forward book (validate.py:464-495,
# out["fitness"] = out[FITNESS_METRIC]). Numbers: tz_sim.py COMMISSION 0.0003,
# PER_NAME_CAP 0.20; tz_walkforward.py MINI_TRAIN 70 / VAL_LEN 30 / MINITEST 30.
_WF_BOOK = '''The book is the ТЗ long-only top-K book with a RUONIA cash leg: the strategy layer is
tuned on a trailing 70-bar mini-train plus a 30-bar validation window, then the book runs
FORWARD through the next 30-bar block, and only those forward blocks are stitched into the
scored equity path. A factor that fits its own tuning window earns nothing here. Execution
is T+1: the weight decided on bar t fills at the t+1 price and first earns the t+1->t+2
return. Each traded side pays 3 bp of notional, no name exceeds 20% of equity, uninvested
capital accrues RUONIA, and dividends accrue x0.87. Fitness is measured on data THROUGH
2021; admission is decided later on UNSEEN 2022-2023.
The full metric card (net_pnl / sharpe / calmar / mdd / sortino plus the IC, decay and
turnover axes) is reported per candidate.
'''

FITNESS_CALMAR = ('Primary key is `fitness` = the CALMAR RATIO of the walk-forward book driven by your\n'
                  'ranking: annualized return divided by the maximum drawdown of the stitched\n'
                  'out-of-sample equity path. A drawdown divides the whole score, so return delivered\n'
                  'through SHALLOW drawdowns beats a larger return bought with a 40% dip.\n'
                  + _WF_BOOK)

FITNESS_SHARPE = ('Primary key is `fitness` = the annualized SHARPE RATIO of the walk-forward book driven\n'
                  'by your ranking: the mean daily return in excess of the RUONIA cash rate divided by\n'
                  'its standard deviation, x sqrt(252). Upside volatility is charged the same as\n'
                  'downside, so a smooth ranking with a modest edge outscores a jumpy one.\n'
                  + _WF_BOOK)

FITNESS_NET_PNL = ('Primary key is `fitness` = the NET PnL of the walk-forward book driven by your ranking:\n'
                   'the cumulative compounded return of the stitched out-of-sample blocks, after fees.\n'
                   'Nothing in the fitness charges for volatility or drawdown, so the drawdown ceiling\n'
                   'and the cross-period consistency gates at selection decide whether a spike counts.\n'
                   + _WF_BOOK)

FITNESS_SORTINO = ('Primary key is `fitness` = the annualized SORTINO RATIO of the walk-forward book driven\n'
                   'by your ranking: the mean return in excess of the RUONIA cash rate divided by the\n'
                   'downside deviation (the standard deviation of the negative returns alone),\n'
                   'x sqrt(252). Upside jumps are free; losing days are what the denominator counts.\n'
                   + _WF_BOOK)

# validate.py:420-438 (_recency_martin, MARTIN_BLOCK 126, MARTIN_HALFLIFE_BLOCKS 2.0,
# MARTIN_LAMBDA_D 0.5, TURNOVER_PENALTY 0.005).
FITNESS_MARTIN = '''Primary key is `fitness` = the recency-weighted MARTIN RATIO of the tail-signal overlay,
minus a dispersion penalty and a turnover penalty. Mechanics: your ranking becomes a
continuous dollar-neutral overlay (top tail long, bottom tail short, weight proportional to
rank confidence, gross 1x, per-name cap 20%); its net returns are cut into 126-bar
half-year blocks; the Martin ratio of each block (annualized return over the Ulcer index of
that block) is averaged with exponential recency weights (half-life 2 blocks, so the last
year dominates). From that score the harness subtracts 0.5 x the recency-weighted standard
deviation of the block ratios and 0.005 x the annual gross turnover of the same book. A
factor whose whole score sits in one half-year block gives it back through the dispersion
term, and a ranking that reshuffles daily gives it back through the turnover term.
Execution is T+1 and each traded side pays 3 bp. Fitness is measured on data THROUGH 2021;
admission is decided later on UNSEEN 2022-2023. The full metric card (martin_recency,
signal_turnover_ann, plus the walk-forward book's net_pnl / sharpe / calmar / mdd and the
decay/turnover axes) is reported per candidate.
'''

FITNESS_TEXT = {
    "ricir": FITNESS_RICIR,
    "rank_ic": FITNESS_RANK_IC,
    "tk_pnl_ulcer": FITNESS_TK_ULCER,
    "tk_martin": FITNESS_TK_MARTIN,
    "calmar": FITNESS_CALMAR,
    "sharpe": FITNESS_SHARPE,
    "net_pnl": FITNESS_NET_PNL,
    "sortino": FITNESS_SORTINO,
    "martin": FITNESS_MARTIN,
}

# --- metrics.yaml fitness descriptions ---------------------------------------------
# One quoted YAML scalar per key; substituted into the `fitness:` spec. The ricir entry is
# the current line of src/alpha_factors/metrics.yaml:7 verbatim (identity round-trip).
METRICS_FIT_RICIR = ('"Primary fitness: metric named by the launch flag — ricir mode (exp_11): annualized '
                     'recency-weighted RankICIR (half-life 252 bars) MINUS 0.005 x annual turnover; martin '
                     'mode (exp_12): recency-weighted Martin ratio (annualized return / Ulcer index of the '
                     'honest tail-signal overlay per half-year block, recent year dominates) MINUS a '
                     'dispersion penalty MINUS 0.005 x annual turnover — high return delivered through '
                     'SHALLOW drawdowns consistently wins; legacy: Calmar | Sharpe | RankIC x100 | net PnL"')

METRICS_FIT = {
    "ricir": METRICS_FIT_RICIR,
    "rank_ic": ('"Primary fitness (rank_ic): mean per-bar cross-sectional Spearman IC of the factor against '
                'the T+2 beta-residual forward return, scaled x100. Ranking skill on every bar; no book, no fees."'),
    "tk_pnl_ulcer": ('"Primary fitness (tk_pnl_ulcer): net_pnl - lambda*Ulcer of the long-only top-10/drop-1 '
                     'book on the walk-forward FORWARD segments (lambda={lam}, light penalty: pnl dominates, '
                     'drawdown depth/length tiebreaks); 3bp per trade side, no cash yield, T+1 fills."'),
    "tk_martin": ('"Primary fitness (tk_martin): Martin ratio of the long-only top-10/drop-1 daily book '
                  '-- (annualized return - annualized RUONIA)/Ulcer index; 3bp per trade side, no cash '
                  'yield, T+1 fills. High return through SHALLOW, SHORT drawdowns wins."'),
    "calmar": ('"Primary fitness (calmar): annualized return over max drawdown of the ТЗ walk-forward book '
               '(70/30/30 windows, forward segments only, 3bp per side, T+1 fills, RUONIA on idle cash)."'),
    "sharpe": ('"Primary fitness (sharpe): annualized Sharpe of the ТЗ walk-forward book, mean daily return '
               'in excess of RUONIA over its standard deviation x sqrt(252)."'),
    "net_pnl": ('"Primary fitness (net_pnl): cumulative compounded net return of the ТЗ walk-forward book '
                'over the stitched forward segments; volatility and drawdown are unpriced here."'),
    "sortino": ('"Primary fitness (sortino): annualized Sortino of the ТЗ walk-forward book, mean excess '
                'return over RUONIA divided by the downside deviation."'),
    "martin": ('"Primary fitness (martin): recency-weighted Martin ratio of the tail-signal overlay over '
               '126-bar blocks (half-life 2 blocks) MINUS 0.5 x the block dispersion MINUS 0.005 x annual '
               'turnover."'),
}

# make_tk_problems.py:154-188, verbatim: the four specs validate.py's tk card needs.
# tk_ruonia_cagr and tk_swaps are emitted but unspecified, which EnsureMetricsStage tolerates.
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


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _valid_fitness(validate_py: Path) -> set[str]:
    """The _VALID_FITNESS set of a validate.py. Missing anchor is a build failure."""
    if not validate_py.is_file():
        raise SystemExit(f"validate.py not found: {validate_py}")
    m = re.search(r"(?ms)^_VALID_FITNESS\s*=\s*(\{.*?\})", validate_py.read_text())
    if not m:
        raise SystemExit("validate.py: _VALID_FITNESS anchor missing")
    return set(ast.literal_eval(m.group(1)))


def _available_pools() -> list[str]:
    if not POOLS_DIR.is_dir():
        return []
    return sorted(d.name for d in POOLS_DIR.iterdir()
                  if d.is_dir() and not d.name.startswith(("_", ".")))


def _pool_files(pool: str) -> tuple[Path, list[str]]:
    """(pool directory, seed file names). index.json is authoritative when present."""
    pool_dir = POOLS_DIR / pool
    if not pool_dir.is_dir():
        raise SystemExit(f"--seeds {pool!r}: no such pool under {POOLS_DIR}; "
                         f"available: {', '.join(_available_pools())}")
    index = pool_dir / "index.json"
    if index.is_file():
        meta = json.loads(index.read_text())
        files = list(meta.get("files") or [])
        count = int(meta.get("count", len(files)))
        if len(files) != count:
            raise SystemExit(f"{index}: count={count} but {len(files)} files listed")
        missing = [f for f in files if not (pool_dir / f).is_file()]
        if missing:
            raise SystemExit(f"{index}: {len(missing)} listed seed files are absent, "
                             f"first: {missing[0]}")
    else:
        # alpha_150 ships without an index.json; fall back to the directory listing.
        files = sorted(p.name for p in pool_dir.glob("*.py") if p.name != "__init__.py")
    if not files:
        raise SystemExit(f"--seeds {pool!r}: pool is empty ({pool_dir})")
    return pool_dir, files


def _wipe(out: Path, src: Path) -> None:
    """Remove the output path so no stale file survives a rebuild."""
    resolved = out.resolve()
    src_resolved = src.resolve()
    forbidden = {REPO.resolve(), (REPO / "src").resolve(), src_resolved,
                 POOLS_DIR.resolve()} | set(src_resolved.parents)
    if resolved in forbidden:
        raise SystemExit(f"--out {out}: refusing to wipe {resolved}")
    if out.is_symlink():
        out.unlink()
        return
    if out.is_dir():
        entries = list(out.iterdir())
        if entries and not (out / "BUILD_INFO.json").is_file():
            raise SystemExit(
                f"--out {out}: holds {len(entries)} entries and no BUILD_INFO.json, "
                "so it was not built by this script; refusing to wipe it")
        shutil.rmtree(out)
        return
    if out.exists():
        out.unlink()


def build_contract(*, fitness: str, pool: str, out: Path, src: Path,
                   ulcer_lambda: float) -> dict:
    """Build the problem directory and return its manifest (also written as BUILD_INFO.json)."""
    src, out = Path(src), Path(out)

    # 1. fitness vocabulary, read out of the source validator
    valid = _valid_fitness(src / "validate.py")
    for name, table in (("FITNESS_TEXT", FITNESS_TEXT), ("METRICS_FIT", METRICS_FIT)):
        if set(table) != valid:
            missing, extra = sorted(valid - set(table)), sorted(set(table) - valid)
            raise SystemExit(
                f"{name} is out of sync with validate.py _VALID_FITNESS: "
                f"missing {missing}, extra {extra}")
    if fitness not in valid:
        raise SystemExit(f"--fitness {fitness!r} is not a recognized fitness metric; "
                         f"valid: {sorted(valid)}")

    # 2. seed pool
    pool_dir, files = _pool_files(pool)
    n_seeds = len(files)

    # 3. wipe and recreate
    _wipe(out, src)
    out.mkdir(parents=True)

    # 4. seeds by relative symlink, never copied
    os.symlink(os.path.relpath(pool_dir, out), out / "initial_programs")

    # 5. context.py and validate.py: byte-identical copies of the source
    for name in ("context.py", "validate.py"):
        source = src / name
        if not source.is_file():
            raise SystemExit(f"{name} not found in {src}")
        shutil.copy2(source, out / name)
        if _sha256(source) != _sha256(out / name):
            raise SystemExit(f"{name}: sha256 mismatch after copy")
    if fitness.startswith("tk_"):
        v = (out / "validate.py").read_text()
        for anchor in ("TK_MODE", "_tk_card_from_wf", 'FITNESS_METRIC == "tk_martin"'):
            if anchor not in v:
                raise SystemExit(f"validate.py: tk dispatch missing (source drifted), "
                                 f"anchor {anchor!r} not found")

    # 6. helper.py = source helper + the pool-operator re-exports
    helper_src = src / "helper.py"
    if not helper_src.is_file():
        raise SystemExit(f"helper.py not found in {src}")
    (out / "helper.py").write_text(helper_src.read_text() + HELPER_EXT)

    # 7. embedded seed_pools/ops.py for the sandbox (python_path = problem.dir)
    sp = out / "seed_pools"
    sp.mkdir()
    shutil.copy2(OPS, sp / "ops.py")
    (sp / "__init__.py").write_text(
        '"""Embedded copy of seed_pools (ops only) for the candidate sandbox."""\n')
    for name in ("helper.py", "validate.py"):
        py_compile.compile(str(out / name), doraise=True)

    # 8. task_description.txt: FITNESS section, HELPERS line, pool note
    td_src = src / "task_description.txt"
    if not td_src.is_file():
        raise SystemExit(f"task_description.txt not found in {src}")
    t = td_src.read_text()
    m = re.search(r"(?ms)^FITNESS\n(.*?)(?=^Selection later applies)", t)
    if not m:
        raise SystemExit("task_description.txt: FITNESS anchor missing")
    lam = f"{ulcer_lambda:g}"
    body = FITNESS_TEXT[fitness]
    if "{lam}" in body:
        body = body.format(lam=lam)
    t = t[:m.start(1)] + body + t[m.end(1):]
    if HELPERS_LINE_OLD not in t:
        raise SystemExit("task_description.txt: HELPERS anchor missing "
                         f"({HELPERS_LINE_OLD.strip()!r})")
    t = t.replace(HELPERS_LINE_OLD, HELPERS_LINE_NEW, 1)
    title, sep, rest = t.partition("\n")
    if not sep:
        raise SystemExit("task_description.txt: title line missing")
    t = (title + "\n"
         + f"\nYou start from a pool of {n_seeds} published factors ({pool}). "
           "Copying or re-weighting\na pool member scores nothing (clone gates collapse "
           "the family). Improve the MECHANISM.\n"
         + rest)
    (out / "task_description.txt").write_text(t)

    # 9. metrics.yaml: fitness description (+ tk_* specs in tk mode)
    y_src = src / "metrics.yaml"
    if not y_src.is_file():
        raise SystemExit(f"metrics.yaml not found in {src}")
    y = y_src.read_text()
    desc = METRICS_FIT[fitness]
    if "{lam}" in desc:
        desc = desc.format(lam=lam)
    y, n_sub = re.subn(r'(?m)^(  fitness:\n    description: ).*$',
                       lambda mo: mo.group(1) + desc, y, count=1)
    if n_sub != 1:
        raise SystemExit("metrics.yaml: fitness description anchor missing")
    if fitness.startswith("tk_"):
        if "tk_martin:" in y:
            raise SystemExit("metrics.yaml: tk_martin spec already present in the source")
        y = y.rstrip("\n") + "\n" + TK_METRIC_SPECS
    (out / "metrics.yaml").write_text(y)

    # 10. manifest
    manifest = {
        "builder": "scripts/build_run_contract.py",
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fitness": fitness,
        "pool": pool,
        "n_seeds": n_seeds,
        "ulcer_lambda": float(ulcer_lambda),
        "src": str(src),
        "sha256": {
            "validate.py": _sha256(src / "validate.py"),
            "context.py": _sha256(src / "context.py"),
            "helper_source": _sha256(helper_src),
            "ops.py": _sha256(OPS),
        },
    }
    (out / "BUILD_INFO.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Build the run problem directory from src/alpha_factors and a seed pool.")
    ap.add_argument("--fitness", required=True,
                    help="fitness metric (validate.py _VALID_FITNESS)")
    ap.add_argument("--seeds", default="alpha_448",
                    help="seed pool under src/seed_pools (default: alpha_448)")
    ap.add_argument("--out", default=str(DEFAULT_OUT),
                    help=f"output problem directory (default: {DEFAULT_OUT})")
    ap.add_argument("--src", default=str(DEFAULT_SRC),
                    help=f"source contract directory (default: {DEFAULT_SRC})")
    ap.add_argument("--ulcer-lambda", type=float, default=DEFAULT_ULCER_LAMBDA,
                    help=f"lambda of the tk_pnl_ulcer fitness (default: {DEFAULT_ULCER_LAMBDA})")
    a = ap.parse_args()
    man = build_contract(fitness=a.fitness, pool=a.seeds, out=Path(a.out),
                         src=Path(a.src), ulcer_lambda=a.ulcer_lambda)
    print(f"OK: {a.out} (fitness={man['fitness']}, pool={man['pool']}, "
          f"{man['n_seeds']} seeds symlinked, ops embedded)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
