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
_VALID_FITNESS set, the FITNESS section, the HELPERS line, the fitness dispatch) is asserted
by name, so a drifted source fails the build instead of silently becoming the contract a
50-epoch run is scored under. The built directory carries:

  initial_programs -> relative symlink into src/seed_pools/<pool> (no seed file is copied),
  context.py, validate.py     byte-identical copies of the source,
  helper.py                   source helper plus the 18 pool-operator re-exports,
  seed_pools/ops.py           embedded so the sandbox (python_path = problem.dir) resolves
                              the seeds' `from seed_pools.ops import ...`,
  task_description.txt        source prose with the FITNESS section of the chosen metric,
  metrics.yaml                source card with the chosen fitness description,
  BUILD_INFO.json             fitness, pool, seed count, source, sha256 of the copies.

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
# По одной секции FITNESS на каждый ключ _VALID_FITNESS из validate.py, то есть на каждый
# из пяти вариантов Э-3. Тексты не содержат ничего, измеренного на окне допуска и позже
# (П-15): ни имён выживших механизмов, ни полосы параметров, ни границы окна.

# --- Общая часть текста: книга, вселенная, исполнение -------------------------------
# Один и тот же абзац у всех пяти вариантов: между ними различается ровно одна величина,
# та, что стоит в `fitness`, и текст обязан это отражать (ограничение 7 отчёта).
_BOOK_TEXT = """The book your ranking drives is long-only: it holds the 10 top-ranked names, swaps at most
one name per bar (sell the worst held once it leaves the top ten, buy the best not-held),
enters each position with an equal share that then drifts with prices, and pays 3 basis
points on both sides of every trade. A position is additionally capped at 5% of the name's
daily ruble turnover, so an illiquid name earns its place in the ranking but not the size.
A name enters the cross-section only while it is liquid: median turnover of the last 60 bars
at least 10 million rubles, at least 250 bars of history, trading on at least 90% of the last
60 bars. Execution is T+1: the weight decided on bar t fills at the t+1 close and first earns
the t+1->t+2 return, so a signal that dies within a day earns nothing.

Every variant subtracts the SAME turnover regularizer, 0.005 x the annual gross turnover of
the book built from your ranking: a ranking that reshuffles daily burns ~0.3-0.6, a slow one
(rank autocorrelation >= 0.9) loses ~0.05. It is identical across variants, so it never
decides which variant wins. Costs themselves are charged inside the simulator, once.

The target you are graded against is the BETA-RESIDUAL return: the stock's return minus its
own beta times the market return, beta estimated on a trailing 250-bar window and applied
with a one-bar lag. Index exposure earns nothing; stock-specific skill does.
The full metric card (rank_ic, rank_icir, rank_icir_recency, martin_recency,
signal_turnover_ann, plus the book's net_pnl / sharpe / calmar / mdd and the decay and
autocorrelation axes) is reported per candidate.
"""

FITNESS_F1 = ("Primary key is `fitness` = the NET PnL of the long-only top-10 book driven by your ranking,\n"
              "minus the turnover regularizer: the cumulative compounded net return over the whole fitness\n"
              "span, after fees. Nothing in this variant charges for volatility or drawdown, so a factor\n"
              "that earned everything in one episode scores as high as one that earned it steadily; the\n"
              "consistency gates at selection are what decide whether a spike counts.\n"
              + _BOOK_TEXT)

FITNESS_F2 = ("Primary key is `fitness` = the mean RankIC of your factor (scaled x100), minus the turnover\n"
              "regularizer. RankIC on a bar is the cross-sectional Spearman correlation between your factor\n"
              "and the T+2 beta-residual forward return; fitness averages it over the span, so a factor that\n"
              "orders the cross-section correctly EVERY bar wins. Because the ordering is what is scored, a\n"
              "monotone factor (wide quantile spread, both tails informative) beats one that only separates\n"
              "the extreme top.\n"
              + _BOOK_TEXT)

FITNESS_F3 = ("Primary key is `fitness` = the annualized RankIC information ratio, minus the turnover\n"
              "regularizer: the mean daily RankIC divided by its own standard deviation, x sqrt(252). A\n"
              "factor with a small but steady edge beats one with the same average IC delivered through a\n"
              "few violent bars. All bars weigh the same here, so an edge that worked years ago counts as\n"
              "much as one that works now.\n"
              + _BOOK_TEXT)

FITNESS_F4 = ("Primary key is `fitness` = annualized RECENCY-WEIGHTED RankICIR, minus the turnover\n"
              "regularizer. Mechanics: the daily RankICs are averaged with exponential recency weights\n"
              "(half-life 252 bars: the last year dominates, the first years barely count), divided by\n"
              "their weighted std and annualized (x sqrt(252)). A factor tuned to one old episode scores\n"
              "nothing; a factor whose edge is alive in the recent regime scores.\n"
              + _BOOK_TEXT)

FITNESS_F5 = ("Primary key is `fitness` = the recency-weighted MARTIN RATIO of the SELECTION series of the\n"
              "book, minus a dispersion penalty and the turnover regularizer. The selection series is the\n"
              "book's daily path with its market part removed (the invested fraction times the market\n"
              "return), so what is scored is the contribution of your RANKING, not the market the book is\n"
              "riding. That series is cut into 126-bar half-year blocks; the Martin ratio of each block\n"
              "(annualized return over the Ulcer index of that block) is averaged with exponential recency\n"
              "weights (half-life 2 blocks), and the recency-weighted dispersion of the block ratios is\n"
              "subtracted. High return delivered through SHALLOW drawdowns, repeated across blocks, wins;\n"
              "a score that sits in one lucky half-year is given back through the dispersion term.\n"
              + _BOOK_TEXT)

FITNESS_TEXT = {
    "f1_net_pnl": FITNESS_F1,
    "f2_ic": FITNESS_F2,
    "f3_icir": FITNESS_F3,
    "f4_ricir": FITNESS_F4,
    "f5_martin": FITNESS_F5,
}

# --- metrics.yaml fitness descriptions ---------------------------------------------
METRICS_FIT = {
    "f1_net_pnl": ('"Primary fitness (f1_net_pnl): cumulative compounded net return of the long-only '
                   'top-10/drop-1 book MINUS 0.005 x annual turnover; volatility and drawdown are '
                   'unpriced here, this is the control variant."'),
    "f2_ic": ('"Primary fitness (f2_ic): mean per-bar cross-sectional Spearman IC of the factor against '
              'the T+2 beta-residual forward return, scaled x100, MINUS 0.005 x annual turnover."'),
    "f3_icir": ('"Primary fitness (f3_icir): annualized RankIC information ratio (mean daily RankIC over '
                'its own standard deviation, x sqrt(252)) MINUS 0.005 x annual turnover; every bar weighs '
                'the same."'),
    "f4_ricir": ('"Primary fitness (f4_ricir): annualized RECENCY-weighted RankICIR (half-life 252 bars) '
                 'MINUS 0.005 x annual turnover; the recent regime dominates."'),
    "f5_martin": ('"Primary fitness (f5_martin): recency-weighted Martin ratio of the book SELECTION series '
                  '(book path net of the invested fraction times the market return) over 126-bar blocks '
                  'MINUS the block dispersion MINUS 0.005 x annual turnover."'),
}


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


def build_contract(*, fitness: str, pool: str, out: Path, src: Path) -> dict:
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
    # Диспетчер приспособленности обязан быть на месте: контракт называет вариант, а
    # считает его validate.py, и расхождение между ними тихо оптимизировало бы не то.
    v = (out / "validate.py").read_text()
    for anchor in ("fitness_core = {", "turnover_reg", f'"{fitness}"'):
        if anchor not in v:
            raise SystemExit(f"validate.py: fitness dispatch missing (source drifted), "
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
    body = FITNESS_TEXT[fitness]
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

    # 9. metrics.yaml: описание приспособленности выбранного варианта
    y_src = src / "metrics.yaml"
    if not y_src.is_file():
        raise SystemExit(f"metrics.yaml not found in {src}")
    y = y_src.read_text()
    desc = METRICS_FIT[fitness]
    y, n_sub = re.subn(r'(?m)^(  fitness:\n    description: ).*$',
                       lambda mo: mo.group(1) + desc, y, count=1)
    if n_sub != 1:
        raise SystemExit("metrics.yaml: fitness description anchor missing")
    (out / "metrics.yaml").write_text(y)

    # 10. manifest
    manifest = {
        "builder": "scripts/build_run_contract.py",
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fitness": fitness,
        "pool": pool,
        "n_seeds": n_seeds,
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
    a = ap.parse_args()
    man = build_contract(fitness=a.fitness, pool=a.seeds, out=Path(a.out),
                         src=Path(a.src))
    print(f"OK: {a.out} (fitness={man['fitness']}, pool={man['pool']}, "
          f"{man['n_seeds']} seeds symlinked, ops embedded)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
