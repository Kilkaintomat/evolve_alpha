#!/usr/bin/env python3
"""Assemble one run's problem directory from src/alpha_factors plus a seed pool.

This replaces the per-experiment snapshot directories (src/alpha_factors_exp17|18|19,
src/alpha_factors_tk_martin, src/alpha_factors_tk_ulcer). Those carried no information
beyond "which fitness", and their helper.py symlink pointed at a file that does NOT
re-export the seed-pool operators the task description tells the LLM to import, which
produced 212-259 `ImportError: cannot import name 'SIGNEDPOWER'/'RSQUARE_T'/... from
'helper'` per run on exp_17/18/19.

src/alpha_factors stays the single source of truth: validate.py, context.py and helper.py
are copied and their sha256 verified against it, and every anchor the build depends on (the
_VALID_FITNESS set, the FITNESS section, the HELPERS line, the fitness dispatch, the
pool-operator re-export in helper.py) is asserted by name, so a drifted source fails the
build instead of silently becoming the contract a 50-epoch run is scored under. The built
directory carries:

  initial_programs -> relative symlink into src/seed_pools/<pool> (no seed file is copied),
  context.py, validate.py, helper.py   byte-identical copies of the source,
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
sys.path.insert(0, str(REPO / "src"))
DEFAULT_SRC = REPO / "src" / "alpha_factors"
POOLS_DIR = REPO / "src" / "seed_pools"
OPS = POOLS_DIR / "ops.py"
DEFAULT_OUT = REPO / "src" / "alpha_factors_run" / "default"

# The 18 operators the source helper.py re-exports from seed_pools.ops (block lives in
# src/alpha_factors/helper.py since 2026-08-13; before that this builder appended it, and
# the contract helper did not match the source byte-for-byte). The unit test imports the
# built helper and checks every one of them resolves; the build asserts the source block.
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

# --- Константы контура, прочитанные из кода ----------------------------------------
# Числа книги и вселенной раньше стояли в тексте вручную и разошлись с кодом: описание
# задачи называло LLM штраф за оборот 0.005 при фактическом 0.0025 и порог ликвидности
# 10 млн руб при фактическом 1 млн. Расхождение одинаково у всех пяти вариантов, поэтому
# сравнение оно не ломало, но модель получала неверную цену оборота и неверную вселенную.
# Теперь каждая величина читается из своего модуля тем же приёмом, что и _VALID_FITNESS:
# регулярным выражением по исходнику, без импорта (сборка контракта идёт без PYTHONPATH=src,
# а импорт validate.py требует корректного ALPHA_FITNESS_METRIC в окружении).
UNIVERSE_PY = REPO / "src" / "foundation" / "universe.py"


def _module_const(path: Path, name: str) -> float:
    """Значение по умолчанию модульной константы вида NAME = float(os.environ.get(..., "x"))."""
    src = path.read_text()
    m = re.search(rf'(?m)^{re.escape(name)}\s*=\s*(?:float|int)\(os\.environ\.get\('
                  rf'\s*"[^"]+"\s*,\s*"([^"]+)"\s*\)\)', src)
    if not m:
        raise SystemExit(f"{path.name}: не нашёл значение по умолчанию константы {name}")
    return float(m.group(1))


def _env_or_const(env: str, path: Path, name: str) -> float:
    """Значение из окружения прогона (run_alpha.sh --config или ключ), иначе из исходника.

    Переменные ALPHA_* читаются модулями при импорте, поэтому прогон с другой книгой или
    вселенной считает по ним; текст для LLM обязан называть те же числа, иначе модель
    пишет альфы под «top-10 и 3 бп», которых в прогоне нет.
    """
    value = os.environ.get(env, "").strip()
    return float(value) if value else _module_const(path, name)


def _rubles(x: float) -> str:
    """1000000.0 -> '1 million', 50000000.0 -> '50 million'."""
    if x >= 1e9:
        return f"{x / 1e9:g} billion"
    if x >= 1e6:
        return f"{x / 1e6:g} million"
    return f"{x:,.0f}"


# --- Общая часть текста: книга, вселенная, исполнение -------------------------------
# Один и тот же абзац у всех пяти вариантов: между ними различается ровно одна величина,
# та, что стоит в `fitness`, и текст обязан это отражать (ограничение 7 отчёта).
def _book_text(src: Path = DEFAULT_SRC) -> str:
    # Штраф из окружения (run_alpha.sh --turnover-penalty), иначе значение по умолчанию
    # validate.py: промпт обязан называть то число, которым прогон реально считает.
    turnover_penalty = float(os.environ.get("ALPHA_TURNOVER_PENALTY")
                             or _module_const(src / "validate.py", "TURNOVER_PENALTY"))
    # TK_FEE записан как float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 10000.0, поэтому
    # из строки читается значение В БАЗИСНЫХ ПУНКТАХ, оно и стоит в тексте.
    fee_bps = _env_or_const("ALPHA_TK_FEE_BPS", src / "validate.py", "TK_FEE")
    from foundation.costs import effective_fee
    fee_bps = effective_fee(fee_bps)
    top_k = int(_env_or_const("ALPHA_TK_TOPK", src / "validate.py", "TK_TOPK"))
    n_drop = int(_env_or_const("ALPHA_TK_NDROP", src / "validate.py", "TK_NDROP"))
    min_adv = _env_or_const("ALPHA_UNIVERSE_MIN_ADV", UNIVERSE_PY, "MIN_ADV_RUB")
    adv_window = int(_env_or_const("ALPHA_UNIVERSE_ADV_WINDOW", UNIVERSE_PY, "ADV_WINDOW"))
    min_history = int(_env_or_const("ALPHA_UNIVERSE_MIN_HISTORY", UNIVERSE_PY, "MIN_HISTORY_BARS"))
    min_traded = _env_or_const("ALPHA_UNIVERSE_MIN_TRADED", UNIVERSE_PY, "MIN_TRADED_FRAC")
    max_names = int(_env_or_const("ALPHA_UNIVERSE_MAX_NAMES", UNIVERSE_PY, "MAX_NAMES"))
    participation = _env_or_const("ALPHA_ADV_PARTICIPATION", UNIVERSE_PY, "PARTICIPATION")
    max_weight = _env_or_const("ALPHA_MAX_WEIGHT", UNIVERSE_PY, "MAX_WEIGHT")
    capital = _env_or_const("ALPHA_BOOK_CAPITAL", UNIVERSE_PY, "BOOK_CAPITAL_RUB")
    return f"""The book your ranking drives is long-only: it holds the {top_k} top-ranked names, swaps at most
{n_drop} name per bar (sell the worst held once it leaves the top ten, buy the best not-held),
enters each position with an equal share that then drifts with prices, and pays {fee_bps:g} basis
points on both sides of every trade. A position is additionally capped at
min({max_weight:g}, {participation:g} x ADV / C) of the book, where ADV is the name's median daily ruble turnover
and C is the book capital, {_rubles(capital)} rubles. An illiquid name therefore earns its place in the
ranking but not the size, and what the cap holds back stays in cash earning nothing rather
than moving to another name.
A name enters the cross-section only while it is liquid: median turnover of the last {adv_window} bars
at least {_rubles(min_adv)} rubles, at least {min_history} bars of history, trading on at least {min_traded:.0%} of the last
{adv_window} bars; of those the {max_names} names with the highest turnover are kept, so the cross-section is
{max_names} names wide once the market is deep enough to fill it. Execution is T+1: the weight decided on
bar t fills at the t+1 close and first earns the t+1->t+2 return, so a signal that dies within
a day earns nothing.

Every variant subtracts the SAME turnover regularizer, {turnover_penalty:g} x the annual gross turnover of
the book built from your ranking: a ranking that reshuffles daily burns ~0.15-0.3, a slow one
(rank autocorrelation >= 0.9) loses ~0.025. It is identical across variants, so it never
decides which variant wins. Costs themselves are charged inside the simulator, once.

The target you are graded against is the BETA-RESIDUAL return: the stock's return minus its
own beta times the market return, beta estimated on a trailing 250-bar window and applied
with a one-bar lag. Index exposure earns nothing; stock-specific skill does.
The full metric card (rank_ic, rank_icir, rank_icir_recency, martin_recency,
signal_turnover_ann, plus the book's net_pnl / sharpe / calmar / mdd and the decay and
autocorrelation axes) is reported per candidate.
"""


_BOOK_TEXT = _book_text()

FITNESS_F1 = ("Objective score (engine key `fitness`) = the NET PnL of the long-only top-10 book driven by your ranking,\n"
              "minus the turnover regularizer: the cumulative compounded net return over the whole evaluation\n"
              "span, after fees. Nothing in this variant charges for volatility or drawdown, so a factor\n"
              "that earned everything in one episode scores as high as one that earned it steadily; the\n"
              "consistency gates at selection are what decide whether a spike counts.\n"
              + _BOOK_TEXT)

FITNESS_F2 = ("Objective score (engine key `fitness`) = the mean RankIC of your factor (scaled x100), minus the turnover\n"
              "regularizer. RankIC on a bar is the cross-sectional Spearman correlation between your factor\n"
              "and the T+2 beta-residual forward return; the objective score averages it over the span, so a factor that\n"
              "orders the cross-section correctly EVERY bar wins. Because the ordering is what is scored, a\n"
              "monotone factor (wide quantile spread, both tails informative) beats one that only separates\n"
              "the extreme top.\n"
              + _BOOK_TEXT)

FITNESS_F3 = ("Objective score (engine key `fitness`) = the annualized RankIC information ratio, minus the turnover\n"
              "regularizer: the mean daily RankIC divided by its own standard deviation, x sqrt(252). A\n"
              "factor with a small but steady edge beats one with the same average IC delivered through a\n"
              "few violent bars. All bars weigh the same here, so an edge that worked years ago counts as\n"
              "much as one that works now.\n"
              + _BOOK_TEXT)

FITNESS_F4 = ("Objective score (engine key `fitness`) = annualized RECENCY-WEIGHTED RankICIR, minus the turnover\n"
              "regularizer. Mechanics: the daily RankICs are averaged with exponential recency weights\n"
              "(half-life 252 bars: the last year dominates, the first years barely count), divided by\n"
              "their weighted std and annualized (x sqrt(252)). A factor tuned to one old episode scores\n"
              "nothing; a factor whose edge is alive in the recent regime scores.\n"
              + _BOOK_TEXT)

FITNESS_F5 = ("Objective score (engine key `fitness`) = the recency-weighted MARTIN RATIO of the SELECTION series of the\n"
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

# --- вариант оценки на бета-нейтральной книге (Э-4, второй вопрос) --------
# Ключ ALPHA_FITNESS_BOOK=b2 переводит f1 и f5 на книгу B2. Осмыслен он только для этих
# двух: f2, f3 и f4 считаются по рангам и книжной величины не содержат вовсе, поэтому
# прогон «F2 на B2» был бы побитовой копией «F2 на B1». Сборка контракта такую пару
# отклоняет, чтобы в сравнении не появилось двух одинаковых прогонов под разными именами.
BOOK_B2_ONLY = ("f1_net_pnl", "f5_martin")

_B2_TEXT = """
B2 uses the best and worst names of the signal (top-k/drop-n membership). Membership
scores are projected off the constant vector and lagged market beta, normalized and
capped at the configured per-name limit. Weights drift between membership changes.
It reports total return, using the panel's dividend convention. Trading commission is
its only modeled monetary cost; borrow fees, spread and market impact are not charged
in B1/B2. The separate final VWAP strategy can model additional costs.
Both signal tails must be informative. Dollar/beta neutrality is targeted at rebalance;
realized neutrality and cap convergence are reported rather than assumed.
"""

FITNESS_F1_B2 = ("Objective score (engine key `fitness`) = the NET PnL of the BETA-NEUTRAL long-short book driven by your\n"
                 "ranking, minus the turnover regularizer: the cumulative compounded net return over the whole\n"
                 "evaluation span, after configured commission (or before commission in gross mode). Nothing in this\n"
                 "variant charges for volatility or drawdown, so a factor that earned everything in one episode\n"
                 "scores as high as one that earned it steadily; the consistency gates at selection are what\n"
                 "decide whether a spike counts.\n"
                 + _BOOK_TEXT + _B2_TEXT)

FITNESS_F5_B2 = ("Objective score (engine key `fitness`) = the recency-weighted MARTIN RATIO of the BETA-NEUTRAL book's daily\n"
                 "path, minus a dispersion penalty and the turnover regularizer. No market part is subtracted\n"
                 "here: the book is neutral by construction, so its path is already the contribution of your\n"
                 "RANKING. That path is cut into 126-bar half-year blocks; the Martin ratio of each block\n"
                 "(annualized return over the Ulcer index of that block) is averaged with exponential recency\n"
                 "weights (half-life 2 blocks), and the recency-weighted dispersion of the block ratios is\n"
                 "subtracted. High return delivered through SHALLOW drawdowns, repeated across blocks, wins;\n"
                 "a score that sits in one lucky half-year is given back through the dispersion term.\n"
                 + _BOOK_TEXT + _B2_TEXT)

FITNESS_TEXT_B2 = {"f1_net_pnl": FITNESS_F1_B2, "f5_martin": FITNESS_F5_B2}


def fitness_text(fitness: str, fitness_book: str = "b1") -> str:
    """Секция FITNESS выбранного варианта под объявленную книгу оценки."""
    if fitness_book == "b2":
        if fitness not in FITNESS_TEXT_B2:
            raise SystemExit(
                f"--fitness-book b2 бессмыслен для {fitness!r}: эта формула считается по "
                f"рангам и книжной величины не содержит, поэтому прогон был бы копией "
                f"прогона на b1. Допустимы {sorted(FITNESS_TEXT_B2)}")
        return FITNESS_TEXT_B2[fitness]
    return FITNESS_TEXT[fitness]

# --- metrics.yaml fitness descriptions ---------------------------------------------
METRICS_FIT = {
    "f1_net_pnl": ('"Primary objective score (f1_net_pnl): cumulative compounded net return of the long-only '
                   'top-10/drop-1 book MINUS 0.005 x annual turnover; volatility and drawdown are '
                   'unpriced here, this is the control variant."'),
    "f2_ic": ('"Primary objective score (f2_ic): mean per-bar cross-sectional Spearman IC of the factor against '
              'the T+2 beta-residual forward return, scaled x100, MINUS 0.005 x annual turnover."'),
    "f3_icir": ('"Primary objective score (f3_icir): annualized RankIC information ratio (mean daily RankIC over '
                'its own standard deviation, x sqrt(252)) MINUS 0.005 x annual turnover; every bar weighs '
                'the same."'),
    "f4_ricir": ('"Primary objective score (f4_ricir): annualized RECENCY-weighted RankICIR (half-life 252 bars) '
                 'MINUS 0.005 x annual turnover; the recent regime dominates."'),
    "f5_martin": ('"Primary objective score (f5_martin): recency-weighted Martin ratio of the book SELECTION series '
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
        raise SystemExit("validate.py: _VALID_OBJECTIVE SCORE anchor missing")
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


_INTRADAY_NOTE = """
DATA CONTOUR: intraday_hour. The panel bars are HOURLY (MOEX main session, bar start
hours 09..18, ~10 bars per trading day; history 2013+). Column `ret` is the TOTAL-RETURN
open-to-open hourly return: together with the standard execution lag this means a signal
computed at the close of hour h is executed at the OPEN of hour h+1
and first earns the open(h+1)->open(h+2) return. Costs follow the configured evaluation mode.
All rolling windows are counted in
BARS of this hourly grid: 250 bars is about five trading weeks, not a year. Overnight and
weekend gaps live in the first bar of each day. Intraday mechanisms (liquidity, momentum
and reversal at hour scale, time-of-day structure, overnight gaps) are in scope.
"""


def _extra_columns_note() -> str:
    """Абзац промпта о дополнительных столбцах панели (run_alpha.sh --extra-columns).

    Пусто без ALPHA_PANEL_EXTRA_PREFIX. Список и описания берутся из <панель>/nhf_columns.json.
    """
    prefix = os.environ.get("ALPHA_PANEL_EXTRA_PREFIX", "").strip()
    if not prefix:
        return ""
    meta_path = Path(os.environ.get("ALPHA_PANEL_DIR", "data/panel")) / "nhf_columns.json"
    if not meta_path.is_file():
        raise SystemExit(f"--extra-columns {prefix}: нет {meta_path} (список и описания столбцов)")
    from foundation.nhf import extra_metadata
    meta, cols = extra_metadata(meta_path.parent, prefix)
    desc = meta.get("descriptions", {})
    lines = "\n".join(f"- {c}" + (f": {desc[c]}" if desc.get(c) else "") for c in cols)
    return ("\nEXTRA DATA: besides the standard columns, panel has {n} market-microstructure "
            "columns ({p}*) built from MOEX trades and the reconstructed order book "
            "(NHFData). Aggregation = {agg}. Availability = {availability}. "
            "Use only completed windows. Never align a value before its publication time. "
            "NaN means no data; do not fill it with zeros or forward-fill it. Coverage varies "
            "by ticker and source; order-book data may end before trades. Monetary features "
            "are source RUB, volumes are source shares, whereas panel prices/volumes use "
            "continuous canonical units. Use dimensionless ratios or explicit conversions. "
            "Investigate order-flow persistence, liquidity-conditioned reversal, order-book "
            "imbalance and completed-window spread stress; no future outcomes or daily-close data. "
            "Read them like any "
            "other column, e.g. panel['{ex}'].unstack('secid').\n{lines}\n").format(
                n=len(cols), p=prefix, agg=meta.get("aggregation", "see nhf_columns.json"),
                availability=meta.get("availability", "see nhf_columns.json"), ex=cols[0], lines=lines)


def _hourly_text(text, annual):
    """Adapt the daily task template without changing the user's custom DESCRIPTION."""
    replacements = {
        "DAILY BARS": "HOURLY BARS", "daily": "hourly",
        "raw close price (rubles)": "close in continuous canonical price units (first open = 100)",
        "hourly total return from adj_close": "open-to-open total return, including 87% of dividends",
        "raw hourly prices (rubles)": "hourly prices in the same continuous canonical units as close",
        "trailing 252-bar dividend sum over close": "trailing 2520-bar dividend yield",
        "t+1 close": "t+1 open", "within a day": "within one bar",
        "one-day": "one-bar", "1-5-21 day": "1-5-21 bar",
        "126-bar half-year blocks": "126-bar blocks", "half-year": "126-bar block",
        "half-life 252 bars: the last year dominates, the first years barely count": "half-life 252 bars: recent bars dominate",
        "sqrt(252)": f"sqrt({annual:g})",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def build_contract(*, fitness: str, pool: str, out: Path, src: Path,
                   fitness_book: str = "b1", contour: str = "daily") -> dict:
    """Build the problem directory and return its manifest (also written as BUILD_INFO.json)."""
    src, out = Path(src), Path(out)
    if contour not in ("daily", "intraday_hour"):
        raise SystemExit(f"--contour {contour!r}: допустимы daily и intraday_hour")

    # 1. fitness vocabulary, read out of the source validator
    valid = _valid_fitness(src / "validate.py")
    for name, table in (("FITNESS_TEXT", FITNESS_TEXT), ("METRICS_FIT", METRICS_FIT)):
        if set(table) != valid:
            missing, extra = sorted(valid - set(table)), sorted(set(table) - valid)
            raise SystemExit(
                f"{name} is out of sync with validate.py _VALID_FITNESS: "
                f"missing {missing}, extra {extra}")
    custom = None
    if fitness == "custom":
        from foundation.objective import load_objective
        custom = load_objective()
        custom_source = Path(os.environ["ALPHA_OBJECTIVE_FILE"]).read_bytes()
        if hashlib.sha256(custom_source).hexdigest() != custom[2]:
            raise ValueError("custom objective changed while building its snapshot; retry")
    if fitness not in valid and custom is None:
        raise SystemExit(f"--fitness {fitness!r} is not a recognized objective formula; "
                         f"valid: {sorted(valid)}")

    # 2. seed pool
    pool_dir, files = _pool_files(pool)
    n_seeds = len(files)
    # Пул дообучения (scripts/build_seed_pool_from_exp.py) несёт происхождение в index.json:
    # текст для LLM и паспорт контракта называют родительский прогон, а не «опубликованные
    # факторы».
    _idx = pool_dir / "index.json"
    provenance = (json.loads(_idx.read_text()).get("provenance") or None) if _idx.is_file() else None

    # 3. wipe and recreate
    _wipe(out, src)
    out.mkdir(parents=True)
    if custom is not None:
        (out / "custom_objective.py").write_bytes(custom_source)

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
    # Диспетчер оценки обязан быть на месте: контракт называет вариант, а
    # считает его validate.py, и расхождение между ними тихо оптимизировало бы не то.
    v = (out / "validate.py").read_text()
    for anchor in ("fitness_core = {", "turnover_reg", f'"{fitness}"'):
        if anchor not in v:
            raise SystemExit(f"validate.py: fitness dispatch missing (source drifted), "
                             f"anchor {anchor!r} not found")

    # 6. helper.py: byte-identical copy; the pool-operator re-export lives in the source
    helper_src = src / "helper.py"
    if not helper_src.is_file():
        raise SystemExit(f"helper.py not found in {src}")
    h = helper_src.read_text()
    if "from seed_pools.ops import" not in h:
        raise SystemExit("helper.py: seed_pools.ops re-export missing (source drifted); "
                         "candidates would lose `from helper import SIGNEDPOWER/...`")
    for op in POOL_OPS:
        if op not in h:
            raise SystemExit(f"helper.py: pool op {op} not re-exported (source drifted)")
    shutil.copy2(helper_src, out / "helper.py")
    if _sha256(helper_src) != _sha256(out / "helper.py"):
        raise SystemExit("helper.py: sha256 mismatch after copy")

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
    annual = float(os.environ.get("ALPHA_ANNUAL_BARS", "2458" if contour == "intraday_hour" else "252"))
    if contour == "intraday_hour":
        t = _hourly_text(t, annual)
    m = re.search(r"(?ms)^OBJECTIVE SCORE\n(.*?)(?=^Selection later applies)", t)
    if not m:
        raise SystemExit("task_description.txt: OBJECTIVE SCORE anchor missing")
    custom_books = _book_text(src).split("\nEvery variant", 1)[0] + _B2_TEXT
    if contour == "intraday_hour":
        custom_books = _hourly_text(custom_books, annual)
    body = (f"Custom objective (larger is better): {custom[1]}\n"
            "This function returns the final score; no extra turnover penalty is added.\n\n" + custom_books
            if custom is not None else fitness_text(fitness, fitness_book))
    from foundation.costs import evaluation_costs
    mode = evaluation_costs()
    if contour == "intraday_hour":
        if custom is None:
            body = _hourly_text(body, annual)
        body += f"Annualization uses {annual:g} bars/year; rolling windows and half-lives stay in bars.\n"
    body += (f"Evaluation cost mode: {mode}. B1/B2 returns and book metrics "
             + ("include the configured trading commission. " if mode == "net" else "exclude trading commission. ")
             + "IC-based objectives do not subtract monetary costs; the turnover regularizer remains separate.\n\n")
    from foundation.trading_calendar import policy
    calendar = policy()
    body += (f"Sunday execution (Europe/Moscow): {calendar['trade_sunday']}. "
             f"Sunday statistical observations: {calendar['sunday_metrics']}. "
             "All bars remain in feature history and price accounting. Existing positions continue "
             "to earn returns/dividends and incur carry on closed execution days. "
             "Full PnL and drawdown always include Sundays.\n\n")
    t = t[:m.start(1)] + body + t[m.end(1):]
    if HELPERS_LINE_OLD not in t:
        raise SystemExit("task_description.txt: HELPERS anchor missing "
                         f"({HELPERS_LINE_OLD.strip()!r})")
    t = t.replace(HELPERS_LINE_OLD, HELPERS_LINE_NEW, 1)
    title, sep, rest = t.partition("\n")
    if not sep:
        raise SystemExit("task_description.txt: title line missing")
    t = (title + "\n"
         + (f"\nYou start from a pool of {n_seeds} factors evolved in an earlier run "
            f"(exp_{provenance['parent_exp']}). They are\nalready good on this task: copying or "
            "re-weighting one scores nothing (clone gates collapse the\nfamily). Improve the "
            "MECHANISM further.\n"
            if provenance and provenance.get("kind") == "warm_start" else
            f"\nYou start from a pool of {n_seeds} published factors ({pool}). "
            "Copying or re-weighting\na pool member scores nothing (clone gates collapse "
            "the family). Improve the MECHANISM.\n")
         + (_INTRADAY_NOTE if contour == "intraday_hour" else "")
         + _extra_columns_note()
         + rest)
    (out / "task_description.txt").write_text(t)

    # 9. metrics.yaml: описание оценки выбранного варианта
    y_src = src / "metrics.yaml"
    if not y_src.is_file():
        raise SystemExit(f"metrics.yaml not found in {src}")
    y = y_src.read_text()
    # Карточка метрик называет тот штраф за оборот, которым прогон считает: в METRICS_FIT
    # стояло 0.005, в metrics.yaml 0.0025, а ключ --turnover-penalty задаёт третье.
    pen = float(os.environ.get("ALPHA_TURNOVER_PENALTY")
                or _module_const(src / "validate.py", "TURNOVER_PENALTY"))
    desc = ("Custom objective; see task description" if custom is not None
            else METRICS_FIT[fitness].replace("0.005 x", f"{pen:g} x"))
    y, n_sub = re.subn(r'(?m)^(  fitness:\n    description: ).*$',
                       lambda mo: mo.group(1) + desc, y, count=1)
    if n_sub != 1:
        raise SystemExit("metrics.yaml: fitness description anchor missing")
    y = y.replace("0.0025 x", f"{pen:g} x")
    if contour == "intraday_hour":
        y = y.replace("sqrt(252)", f"sqrt({annual:g})")
    (out / "metrics.yaml").write_text(y)

    # 10. manifest
    manifest = {
        "builder": "scripts/build_run_contract.py",
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fitness": fitness,
        "fitness_book": fitness_book,
        "contour": contour,
        "evaluation_costs": mode,
        "custom_objective": {"description": custom[1], "sha256": custom[2]} if custom is not None else None,
        "pool": pool,
        "n_seeds": n_seeds,
        # дообучение: родительский прогон и правило выбора альф (None = обычный пул)
        "pool_provenance": provenance,
        "pool_index_sha256": _sha256(_idx) if _idx.is_file() else None,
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
    ap.add_argument("--objective", "--fitness", dest="fitness", required=True,
                    help="objective formula")
    ap.add_argument("--objective-file", help="Python file defining DESCRIPTION and evaluate")
    ap.add_argument("--seeds", default="alpha_448",
                    help="seed pool under src/seed_pools (default: alpha_448)")
    ap.add_argument("--out", default=str(DEFAULT_OUT),
                    help=f"output problem directory (default: {DEFAULT_OUT})")
    ap.add_argument("--src", default=str(DEFAULT_SRC),
                    help=f"source contract directory (default: {DEFAULT_SRC})")
    ap.add_argument("--evaluation-book", "--fitness-book", dest="fitness_book", choices=["b1", "b2"], default="b1",
                    help="книга, с которой оценка берёт числа: b1 (по умолчанию, "
                         "long-only top-k/drop-n) или b2 (бета-нейтральная, Э-4). Осмыслен "
                         f"только для {', '.join(BOOK_B2_ONLY)}: остальные формулы считаются "
                         "по рангам и книжной величины не содержат")
    ap.add_argument("--contour", choices=["daily", "intraday_hour"], default="daily",
                    help="контур данных: daily (по умолчанию) или intraday_hour (часовая "
                         "панель, тайминг по опенам; в task_description добавляется "
                         "абзац о часовых барах)")
    a = ap.parse_args()
    if a.objective_file:
        os.environ["ALPHA_OBJECTIVE_FILE"] = a.objective_file
    man = build_contract(fitness=a.fitness, pool=a.seeds, out=Path(a.out),
                         src=Path(a.src), fitness_book=a.fitness_book, contour=a.contour)
    print(f"OK: {a.out} (objective={man['fitness']} на книге {man['fitness_book']}, "
          f"pool={man['pool']}, {man['n_seeds']} seeds symlinked, ops embedded)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
