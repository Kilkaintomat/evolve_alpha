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

HELPERS_BLOCK_START = "Available via `from helper import *`:\n"

# Группы операторов для текста. Имена берутся из настоящих сигнатур (см. _helpers_block),
# здесь задан только ПОРЯДОК подачи: как оператор классифицируется, из кода не выводится.
HELPER_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("cross-sectional (per bar)", ("RANK", "ZSCORE", "SCALE")),
    ("time series (trailing)", ("TS_MEAN", "TS_STD", "TS_SKEW", "TS_MAX", "TS_MIN", "TS_SUM",
                                "TS_RANK", "TS_ARGMAX", "TS_ARGMIN", "EMA", "DELTA", "SHIFT",
                                "DECAYLINEAR", "REGBETA", "CORR", "TS_CORR")),
    ("elementwise", ("SIGN", "LOG", "ABS")),
)
HELPER_ALIASES = {"abs": "ABS"}


def _helper_exports(path: Path) -> list[str]:
    """Read the literal public API without importing candidate dependencies."""
    exports: list[str] = []
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            exports = ast.literal_eval(node.value)
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) \
                and node.target.id == "__all__" and isinstance(node.op, ast.Add):
            exports = exports + ast.literal_eval(node.value)
    if not exports or not all(isinstance(n, str) for n in exports):
        raise SystemExit("helper.py: __all__ must be a nonempty literal list of names")
    if len(exports) != len(set(exports)):
        raise SystemExit("helper.py: duplicate names in __all__")
    return exports


def _signatures(path: Path) -> dict[str, str]:
    """{'RESI_T': 'RESI_T(x, d)'} по определениям верхнего уровня модуля."""
    out: dict[str, str] = {}
    for m in re.finditer(r"(?m)^def ([A-Z][A-Z_0-9]*)\(([^)]*)\)", path.read_text()):
        name, args = m.group(1), m.group(2)
        # аннотации типов в тексте контракта лишние: важны имена и ЧИСЛО аргументов
        clean = ", ".join(a.split(":")[0].split("=")[0].strip()
                          for a in args.split(",") if a.strip())
        out[name] = f"{name}({clean})"
    return out


def _helpers_block(src: Path) -> str:
    """Секция HELPERS с ТОЧНЫМИ сигнатурами, собранная из helper.py и ops.py.

    Прогон exp31 2026-09-03 дал 45% падений стадий на браке от модели, и почти половина
    приходилась ровно на эти две вещи: RESI_T вызывался тремя аргументами вместо двух
    (28 раз), а REGBETA / ZSCORE / EMA импортировались из seed_pools.ops, где их нет
    (17 раз) — helper определяет их сам, а пуловые операторы РЕЭКСПОРТИРУЕТ, поэтому
    второй импорт не нужен вовсе. Ни сигнатур, ни правила импорта в контракте не было.

    Сигнатуры берутся из кода; перечень сверяется с __all__. Новый экспорт без
    документации останавливает сборку, чтобы список оставался исчерпывающим.
    """
    helper_sigs = _signatures(src / "helper.py")
    ops_sigs = _signatures(OPS)
    missing = [n for _, names in HELPER_GROUPS for n in names if n not in helper_sigs]
    if missing:
        raise SystemExit(f"helper.py: в HELPER_GROUPS есть имена без определения: {missing}")
    missing_ops = [n for n in POOL_OPS if n not in ops_sigs]
    if missing_ops:
        raise SystemExit(f"seed_pools/ops.py: нет определений {missing_ops}")
    documented = {n for _, names in HELPER_GROUPS for n in names} | set(POOL_OPS) \
        | set(HELPER_ALIASES)
    exported = set(_helper_exports(src / "helper.py"))
    if documented != exported:
        raise SystemExit("helper.py: exhaustive operator list differs from __all__: "
                         f"undocumented={sorted(exported - documented)}, "
                         f"not_exported={sorted(documented - exported)}")

    lines = ["IMPORT RULE: take EVERY operator from `helper`, and only from there\n",
             "(`from helper import *`). helper also\n",
             "RE-EXPORTS the pool operators, so `from seed_pools.ops import ...` is never needed and\n",
             "FAILS for every name helper defines itself (REGBETA, ZSCORE, EMA, TS_*, RANK...).\n",
             "EXHAUSTIVE OPERATOR LIST: the names below are the complete public helper API.\n",
             "Do not invent operator names, alternate spellings, imports, or argument counts.\n",
             "If an operator is absent, express it with the listed operators and permitted\n",
             "Python/NumPy/pandas operations; do not assume another helper exists.\n",
             "Signatures are exact: a wrong argument COUNT is a hard failure, not a warning.\n",
             "PANDAS ALIGNMENT: factor rows are timestamps and columns are secids.\n",
             "A timestamp-indexed Series must be combined with a factor DataFrame using\n",
             "`.mul(series, axis=0)`, `.sub(series, axis=0)`, or the matching explicit-axis method.\n",
             "Plain DataFrame * Series aligns the Series to COLUMNS and may create thousands\n",
             "of timestamp columns. reindex_like(DataFrame) does not broadcast a Series to rows.\n",
             "Preserve the close-price matrix index and secid columns throughout the factor.\n"]
    for title, names in HELPER_GROUPS:
        lines.append(f"  {title}:\n")
        for n in names:
            lines.append(f"      {helper_sigs[n]}\n")
    lines.append("  pool operators (same import, re-exported by helper):\n")
    for n in POOL_OPS:
        lines.append(f"      {ops_sigs[n]}\n")
    lines.append("  explicit aliases (same import):\n")
    for alias, target in HELPER_ALIASES.items():
        lines.append(f"      {alias}{helper_sigs[target][len(target):]} = {target}; "
                     "absolute value, preserving labels and missing values\n")
    return "".join(lines)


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
# --- параметры контура для ТЕКСТА контракта (2026-09-03) -------------------------------
#
# Всё, что ниже, было зашито дневными числами, и на часовом прогоне exp_30 контракт
# противоречил и себе, и коду: заголовок объявлял DAILY BARS, врезка контура ниже —
# HOURLY; текст обещал x sqrt(252), тогда как код после правки аннуализации считает
# sqrt(2458); в metrics.yaml строка про фитнес говорила «MINUS 0.005 x annual turnover»,
# а строка про сам оборот — «0.0025 x this is SUBTRACTED», расходясь вдвое с кодом.
# Модель-мутатор читает ровно этот текст и ничего кроме него, поэтому числа здесь
# берутся из констант кода, а не переписываются руками.
_CONTOUR_BARS = {"daily": 252.0, "intraday_hour": 2458.0}
_CONTOUR_HORIZON = {"daily": 1, "intraday_hour": 10}


def _contour_params(contour: str) -> dict:
    """Числа контура для текста: год в барах, горизонт удержания, каденция книги.

    Переменные окружения перекрывают дефолт контура, потому что их выставляет лончер и
    именно их прочитает код кандидата; текст обязан описывать ТО ЖЕ, что посчитается.
    """
    annual = float(os.environ.get("ALPHA_ANNUAL_BARS", _CONTOUR_BARS[contour]))
    horizon = int(os.environ.get("ALPHA_EVAL_HORIZON_BARS", _CONTOUR_HORIZON[contour]))
    rebalance = int(os.environ.get("ALPHA_TK_REBALANCE", _CONTOUR_HORIZON[contour]))
    bars_per_day = 10 if contour == "intraday_hour" else 1
    return {"annual": annual, "horizon": horizon, "rebalance": rebalance,
            "bars_per_day": bars_per_day, "bar": "hour" if bars_per_day > 1 else "day",
            "contour": contour}


def _churn_sentence(p: dict) -> str:
    """Порядок величины штрафа. Дневные числа замерены на дневном контуре (П-16) и на
    часовом не проверялись, поэтому туда идёт качественная формулировка, а не чужие цифры."""
    if p["bars_per_day"] == 1:
        return ("a ranking that reshuffles daily burns ~0.15-0.3, a slow one\n"
                "(rank autocorrelation >= 0.9) loses ~0.025.")
    return ("a ranking that reshuffles at\nevery rebalance burns the most, a slow one "
            "(rank autocorrelation >= 0.9) the least.")


def _exec_sentence(p: dict) -> str:
    """Тайминг исполнения словами контура: на часовом он по ОТКРЫТИЮ следующего бара."""
    if p["contour"] == "intraday_hour":
        return ("Execution: the weight decided at the close of hour h is filled at the OPEN of hour\n"
                "h+1 and first earns the open(h+1)->open(h+2) move, so a signal that is gone within one\n"
                "hour earns nothing.")
    return ("Execution is T+1: the weight decided on\n"
            "bar t fills at the t+1 close and first earns the t+1->t+2 return, so a signal that dies within\n"
            "a day earns nothing.")


def _holding_sentence(p: dict) -> str:
    """Горизонт удержания. Пока он равен единице, говорить о нём отдельно нечего."""
    if p["horizon"] <= 1 and p["rebalance"] <= 1:
        return ""
    return (f"HOLDING HORIZON: the book is rebalanced once every {p['rebalance']} bars "
            f"({p['rebalance'] / p['bars_per_day']:.0f} trading day{'' if p['rebalance'] == p['bars_per_day'] else 's'}) and\n"
            f"between rebalances it just drifts with prices, paying no commission. You are graded on the\n"
            f"CUMULATIVE beta-residual return of those {p['horizon']} bars, not on the next bar alone. A ranking\n"
            f"that is right about the next hour but wrong about the rest of the day scores nothing here,\n"
            f"and a mechanism that needs to be re-traded every hour cannot be expressed at all.")


def _span(bars: float, p: dict) -> str:
    """Словами: сколько торгового времени занимает столько баров этого контура."""
    if p["bars_per_day"] == 1:
        return f"{bars:g} bars"
    days = bars / p["bars_per_day"]
    if days < 1.5:
        return f"{bars:g} bars ({days:.1f} trading days)"
    if days < 45:
        return f"{bars:g} bars (about {days:.0f} trading days)"
    return f"{bars:g} bars (about {days / 252:.1f} trading years)"


def _book_text(src: Path = DEFAULT_SRC, contour: str = "daily") -> str:
    p = _contour_params(contour)
    turnover_penalty = _module_const(src / "validate.py", "TURNOVER_PENALTY")
    # TK_FEE записан как float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 10000.0, поэтому
    # из строки читается значение В БАЗИСНЫХ ПУНКТАХ, оно и стоит в тексте.
    fee_bps = _module_const(src / "validate.py", "TK_FEE")
    top_k = int(_module_const(src / "validate.py", "TK_TOPK"))
    n_drop = int(_module_const(src / "validate.py", "TK_NDROP"))
    min_adv = _module_const(UNIVERSE_PY, "MIN_ADV_RUB")
    adv_window = int(_module_const(UNIVERSE_PY, "ADV_WINDOW"))
    min_history = int(_module_const(UNIVERSE_PY, "MIN_HISTORY_BARS"))
    min_traded = _module_const(UNIVERSE_PY, "MIN_TRADED_FRAC")
    max_names = int(_module_const(UNIVERSE_PY, "MAX_NAMES"))
    participation = _module_const(UNIVERSE_PY, "PARTICIPATION")
    max_weight = _module_const(UNIVERSE_PY, "MAX_WEIGHT")
    capital = _module_const(UNIVERSE_PY, "BOOK_CAPITAL_RUB")
    return f"""The book your ranking drives is long-only: it holds the {top_k} top-ranked names, swaps at most
{n_drop} name per rebalance (sell the worst held once it leaves the top ten, buy the best not-held),
enters each position with an equal share that then drifts with prices, and pays {fee_bps:g} basis
points on both sides of every trade. A position is additionally capped at
min({max_weight:g}, {participation:g} x ADV / C) of the book, where ADV is the name's median ruble turnover per bar
and C is the book capital, {_rubles(capital)} rubles. An illiquid name therefore earns its place in the
ranking but not the size, and what the cap holds back stays in cash earning nothing rather
than moving to another name.
A name enters the cross-section only while it is liquid: median turnover of the last {adv_window} bars
at least {_rubles(min_adv)} rubles, at least {min_history} bars of history, trading on at least {min_traded:.0%} of the last
{adv_window} bars; of those the {max_names} names with the highest turnover are kept, so the cross-section is
{max_names} names wide once the market is deep enough to fill it. {_exec_sentence(p)}

{_holding_sentence(p)}

Every variant subtracts the SAME turnover regularizer, {turnover_penalty:g} x the annual gross turnover of
the book built from your ranking (annual = {p['annual']:g} bars of this grid): {_churn_sentence(p)} It is
identical across variants, so it never decides which variant wins. Costs themselves are
charged inside the simulator, once.

The target you are graded against is the BETA-RESIDUAL return: the stock's return minus its
own beta times the market return, beta estimated on a trailing window of {_span(250, p)} and
applied with a one-bar lag. Index exposure earns nothing; stock-specific skill does.
The full metric card (rank_ic, rank_icir, rank_icir_recency, martin_recency,
signal_turnover_ann, plus the book's net_pnl / sharpe / calmar / mdd and the decay and
autocorrelation axes) is reported per candidate.
"""


def _fitness_texts(src: Path, contour: str) -> dict[str, str]:
    """Секции FITNESS под контур: все числа берутся из констант кода, не из памяти.

    До 2026-09-03 это были модульные константы с зашитыми sqrt(252), «half-life 252 bars:
    the last year dominates» и «126-bar half-year blocks». На часовом контуре каждое из
    этих утверждений ложно: 252 бара это 25 торговых дней, 126 баров — 12.6, а
    аннуализация идёт по 2458 барам.
    """
    p = _contour_params(contour)
    book = _book_text(src, contour)
    ann = p["annual"]
    halflife = _module_const(src / "validate.py", "FITNESS_HALFLIFE")
    block = int(_module_const(src / "validate.py", "MARTIN_BLOCK"))
    horizon = p["horizon"]
    tgt = (f"the CUMULATIVE beta-residual return of the {horizon} bars the book holds"
           if horizon > 1 else "the T+2 beta-residual forward return")

    f1 = ("Primary key is `fitness` = the NET PnL of the long-only top-10 book driven by your ranking,\n"
          "minus the turnover regularizer: the cumulative compounded net return over the whole fitness\n"
          "span, after fees. Nothing in this variant charges for volatility or drawdown, so a factor\n"
          "that earned everything in one episode scores as high as one that earned it steadily; the\n"
          "consistency gates at selection are what decide whether a spike counts.\n" + book)

    f2 = (f"Primary key is `fitness` = the mean RankIC of your factor (scaled x100), minus the turnover\n"
          f"regularizer. RankIC on a bar is the cross-sectional Spearman correlation between your factor\n"
          f"and {tgt};\nfitness averages it over the span, so a factor that\n"
          f"orders the cross-section correctly EVERY bar wins. Because the ordering is what is scored, a\n"
          f"monotone factor (wide quantile spread, both tails informative) beats one that only separates\n"
          f"the extreme top.\n" + book)

    f3 = (f"Primary key is `fitness` = the annualized RankIC information ratio, minus the turnover\n"
          f"regularizer: the mean per-bar RankIC divided by its own standard deviation, x sqrt({ann:g}). A\n"
          f"factor with a small but steady edge beats one with the same average IC delivered through a\n"
          f"few violent bars. All bars weigh the same here, so an edge that worked years ago counts as\n"
          f"much as one that works now.\n" + book)

    f4 = (f"Primary key is `fitness` = annualized RECENCY-WEIGHTED RankICIR, minus the turnover\n"
          f"regularizer. Mechanics: the per-bar RankICs are averaged with exponential recency weights\n"
          f"(half-life {_span(halflife, p)}: recent bars dominate, the earliest barely count), divided by\n"
          f"their weighted std and annualized (x sqrt({ann:g})). A factor tuned to one old episode scores\n"
          f"nothing; a factor whose edge is alive in the recent regime scores.\n" + book)

    f5 = (f"Primary key is `fitness` = the recency-weighted MARTIN RATIO of the SELECTION series of the\n"
          f"book, minus a dispersion penalty and the turnover regularizer. The selection series is the\n"
          f"book's path with its market part removed (the invested fraction times the market\n"
          f"return), so what is scored is the contribution of your RANKING, not the market the book is\n"
          f"riding. That series is cut into blocks of {_span(block, p)}; the Martin ratio of each block\n"
          f"(annualized return over the Ulcer index of that block) is averaged with exponential recency\n"
          f"weights (half-life 2 blocks), and the recency-weighted dispersion of the block ratios is\n"
          f"subtracted. High return delivered through SHALLOW drawdowns, repeated across blocks, wins;\n"
          f"a score that sits in one lucky block is given back through the dispersion term.\n" + book)

    return {"f1_net_pnl": f1, "f2_ic": f2, "f3_icir": f3, "f4_ricir": f4, "f5_martin": f5}


# Ключ ALPHA_FITNESS_BOOK=b2 переводит f1 и f5 на книгу B2. Осмыслен он только для этих
# двух: f2, f3 и f4 считаются по рангам и книжной величины не содержат вовсе, поэтому
# прогон «F2 на B2» был бы побитовой копией «F2 на B1». Сборка контракта такую пару
# отклоняет, чтобы в сравнении не появилось двух одинаковых прогонов под разными именами.
BOOK_B2_ONLY = ("f1_net_pnl", "f5_martin")

_B2_TEXT = """
THIS RUN SCORES YOU ON THE BETA-NEUTRAL BOOK, NOT ON THE LONG-ONLY ONE. The long-only book
above is still built and reported, but the fitness reads the second construction: your
ranking is turned into a cross-sectional rank, centred, projected onto the complement of
the plane spanned by the ones vector and the vector of betas (so both the dollar exposure
and the beta exposure of the book are zero), normalised to a gross of 1, capped at 20% per
name, and iterated until the projection and the cap agree. The short leg pays the RUONIA
rate plus a 2% annual spread on its market value and hands the full dividend to the lender,
while the long leg keeps the dividend net of tax; the result is stated in the conservative
convention, where the proceeds of the short sale do not earn anything.
What this changes for you: market exposure earns nothing here, in either direction. A
factor that ranks high-beta names on top wins nothing when the market rises, because the
projection removes exactly that part of the book. BOTH tails must be informative, since the
bottom of your ranking is sold short and pays the borrow cost; a ranking that only
identifies winners leaves the short leg to lose money on its own.
"""

def _fitness_texts_b2(src: Path, contour: str) -> dict[str, str]:
    """Секции FITNESS для книги B2. Те же числа из кода, что и у книги B1."""
    p = _contour_params(contour)
    book = _book_text(src, contour)
    block = int(_module_const(src / "validate.py", "MARTIN_BLOCK"))

    f1 = ("Primary key is `fitness` = the NET PnL of the BETA-NEUTRAL long-short book driven by your\n"
          "ranking, minus the turnover regularizer: the cumulative compounded net return over the whole\n"
          "fitness span, after fees, borrow cost and dividends paid to the lender. Nothing in this\n"
          "variant charges for volatility or drawdown, so a factor that earned everything in one episode\n"
          "scores as high as one that earned it steadily; the consistency gates at selection are what\n"
          "decide whether a spike counts.\n" + book + _B2_TEXT)

    f5 = (f"Primary key is `fitness` = the recency-weighted MARTIN RATIO of the BETA-NEUTRAL book's\n"
          f"path, minus a dispersion penalty and the turnover regularizer. No market part is subtracted\n"
          f"here: the book is neutral by construction, so its path is already the contribution of your\n"
          f"RANKING. That path is cut into blocks of {_span(block, p)}; the Martin ratio of each block\n"
          f"(annualized return over the Ulcer index of that block) is averaged with exponential recency\n"
          f"weights (half-life 2 blocks), and the recency-weighted dispersion of the block ratios is\n"
          f"subtracted. High return delivered through SHALLOW drawdowns, repeated across blocks, wins;\n"
          f"a score that sits in one lucky block is given back through the dispersion term.\n"
          + book + _B2_TEXT)

    return {"f1_net_pnl": f1, "f5_martin": f5}


def fitness_text(fitness: str, fitness_book: str = "b1", *,
                 src: Path = DEFAULT_SRC, contour: str = "daily") -> str:
    """Секция FITNESS выбранного варианта под объявленную книгу и контур."""
    if fitness_book == "b2" and not (__import__("os").environ.get("ALPHA_ROBUST_PROTOCOL") == "1" and fitness == "f2_ic"):
        texts = _fitness_texts_b2(src, contour)
        if fitness not in texts:
            raise SystemExit(
                f"--fitness-book b2 бессмыслен для {fitness!r}: эта формула считается по "
                f"рангам и книжной величины не содержит, поэтому прогон был бы копией "
                f"прогона на b1. Допустимы {sorted(texts)}")
        return texts[fitness]
    return _fitness_texts(src, contour)[fitness]


# --- metrics.yaml fitness descriptions ---------------------------------------------
def _metrics_fit(src: Path, contour: str) -> dict[str, str]:
    """Строка description для поля fitness в metrics.yaml, по варианту.

    Раньше это была таблица с зашитым «MINUS 0.005 x annual turnover» — вдвое больше
    фактического штрафа 0.0025, причём соседняя строка того же metrics.yaml называла
    правильное число. Теперь величина одна и берётся из validate.py.
    """
    p = _contour_params(contour)
    pen = _module_const(src / "validate.py", "TURNOVER_PENALTY")
    halflife = _module_const(src / "validate.py", "FITNESS_HALFLIFE")
    block = int(_module_const(src / "validate.py", "MARTIN_BLOCK"))
    ann = p["annual"]
    tgt = (f"the CUMULATIVE beta-residual return of the {p['horizon']} bars held"
           if p["horizon"] > 1 else "the T+2 beta-residual forward return")
    reg = f"MINUS {pen:g} x annual turnover"
    return {
        "f1_net_pnl": ('"Primary fitness (f1_net_pnl): cumulative compounded net return of the long-only '
                       f'top-10/drop-1 book {reg}; volatility and drawdown are '
                       'unpriced here, this is the control variant."'),
        "f2_ic": ('"Primary fitness (f2_ic): mean per-bar cross-sectional Spearman IC of the factor against '
                  f'{tgt}, scaled x100, {reg}."'),
        "f3_icir": ('"Primary fitness (f3_icir): annualized RankIC information ratio (mean per-bar RankIC over '
                    f'its own standard deviation, x sqrt({ann:g})) {reg}; every bar weighs '
                    'the same."'),
        "f4_ricir": ('"Primary fitness (f4_ricir): annualized RECENCY-weighted RankICIR (half-life '
                     f'{halflife:g} bars) {reg}; the recent regime dominates."'),
        "f5_martin": ('"Primary fitness (f5_martin): recency-weighted Martin ratio of the book SELECTION series '
                      f'(book path net of the invested fraction times the market return) over {block}-bar blocks '
                      f'MINUS the block dispersion {reg}."'),
    }


# --- адаптация исходной прозы под часовой контур (2026-09-03) -----------------------
#
# src/alpha_factors/task_description.txt остаётся ДНЕВНЫМ документом: он описывает
# основной контур, и переписывать его под второй значило бы держать два расходящихся
# текста. Часовой контур получает те же слова с точечными заменами, каждая из которых
# обязана сработать РОВНО ОДИН раз — иначе сборка падает. Это тот же приём, которым
# сборка уже защищает якоря FITNESS и HELPERS: дрейф исходника ломает сборку, а не
# превращается молча в контракт, под который считается пятидесятиэпоховый прогон.
_HOURLY_SUBS: tuple[tuple[str, str], ...] = (
    ("TASK: SINGLE-STOCK ALPHA FACTOR (MOEX, DAILY BARS)",
     "TASK: SINGLE-STOCK ALPHA FACTOR (MOEX, HOURLY BARS)"),
    ("MultiIndex (begin, secid), daily bars, past-only by construction",
     "MultiIndex (begin, secid), HOURLY bars (10 per trading day), past-only by construction"),
    ("  ret         daily total return from adj_close",
     "  ret         total return from adj_close, open-to-open on the hourly grid"),
    ("  div_yield   trailing 252-bar dividend sum over close",
     "  div_yield   trailing 2520-bar (about one year) dividend sum over close"),
    ("  open, high, low   raw daily prices (rubles)",
     "  open, high, low   raw prices of the hour bar (rubles)"),
    ("  turnover    volume / shares outstanding (daily turnover ratio)",
     "  turnover    volume / shares outstanding (turnover ratio of the bar)"),
    ("  mkt_ret     IMOEX daily return (use for beta and residual factors)",
     "  mkt_ret     IMOEX return on the bar (use for beta and residual factors)"),
    ("Admission reads the ABSOLUTE t-statistic of your daily IC series",
     "Admission reads the ABSOLUTE t-statistic of your per-bar IC series"),
    ("  * short-term reversal re-spellings (1-5-21 day return flips);",
     "  * short-term reversal re-spellings (return flips over 10-50-210 bars, i.e. 1-5-21 days);"),
    ("  * one-day signals of any mechanism (they die on the t+1 fill and the turnover costs).",
     "  * signals that live one or two BARS (they die on the next-open fill and the turnover costs)."),
    ("Window arguments count daily bars.",
     "Window arguments count HOURLY bars: 10 bars is one trading day, 50 is a week, 2458 a year."),
    ("beta, distance to the rolling high, MAX-daily-return lottery (negative), dividend yield, and their",
     "beta, distance to the rolling high, MAX-return lottery (negative), dividend yield, and their"),
    ("is reported next to it; slow signals survive the fill lag and the turnover costs, one-day signals",
     "is reported next to it; slow signals survive the fill lag and the turnover costs, one-bar signals"),
)

# Слова, которых в часовом контракте быть не должно ни при каких условиях. Проверка идёт
# по СОБРАННОМУ тексту, то есть покрывает и прозу, и подставленную секцию FITNESS, и
# врезку контура: одна забытая формулировка в любом из трёх мест уводит мутации на
# дневной масштаб, а заметить это по результату прогона невозможно.
_HOURLY_FORBIDDEN = (
    "DAILY BARS", "daily bars", "daily total return", "daily prices",
    "daily turnover ratio", "IMOEX daily return", "daily IC series", "daily RankIC",
    "count daily bars", "sqrt(252)", "t+1 close", "one-day signals",
    "half-life 252 bars: the last year", "126-bar half-year",
    "x 252)", "sum|dw| x 252", "0.005 x annual turnover",
)


# Те же замены для metrics.yaml: карта метрик тоже уезжает в контекст модели, и её
# описания были дневными («half-life 252 bars», «sum|dw| x 252», «daily returns»).
_HOURLY_SUBS_YAML: tuple[tuple[str, str], ...] = (
    ("Annualized Sharpe of the ТЗ walk-forward book's daily returns in excess of RUONIA",
     "Annualized Sharpe of the ТЗ walk-forward book's per-bar returns in excess of RUONIA"),
    ("Annualized recency-weighted RankICIR (half-life 252 bars) vs the residual return at t+2",
     "Annualized recency-weighted RankICIR (half-life 252 bars = 25 trading days on this grid) "
     "vs the cumulative residual return of the bars the book holds"),
    ("(sum|dw| x 252); 0.0025 x this is SUBTRACTED",
     "(sum|dw| x 2458 bars per year); 0.0025 x this is SUBTRACTED"),
    ("Realized beta of the B2 book measured after the fact by regressing its daily return on the market",
     "Realized beta of the B2 book measured after the fact by regressing its per-bar return on the market"),
    ("Recency-weighted Martin ratio of the B2 daily path",
     "Recency-weighted Martin ratio of the B2 path"),
)


def _contourize_yaml(text: str, contour: str) -> str:
    """Часовые замены карты метрик, с тем же требованием ровно одного попадания."""
    if contour != "intraday_hour":
        return text
    for old, new in _HOURLY_SUBS_YAML:
        n = text.count(old)
        if n != 1:
            raise SystemExit(
                f"часовая адаптация metrics.yaml: строка {old[:60]!r} встречается {n} раз, "
                "ожидался ровно один; обновите _HOURLY_SUBS_YAML.")
        text = text.replace(old, new, 1)
    return text


def _evolution_prompt_manifest(manifest: dict) -> dict:
    """Explicit allowlist: private evaluation dates and selection rules never serialize."""
    keys = ("development_start", "development_end_exclusive", "purge_bars",
            "horizon_bars", "rebalance_bars", "fitness_block_dispersion_penalty",
            "min_ic_observations_per_block", "min_coverage_per_block",
            "min_valid_ic_fraction_per_block", "require_all_blocks", "execution")
    public = {key: manifest[key] for key in keys if key in manifest}
    public["blocks"] = [{key: block[key] for key in ("id", "start", "end_exclusive")}
                        for block in manifest["blocks"] if block["role"] == "evolution"]
    return public


def _robust_task(text: str, manifest: dict, n_seeds: int, pool: str, fitness_book: str = "b1") -> str:
    """Reuse the data/helper API, replacing the entire obsolete research protocol."""
    def section(start: str, end: str) -> str:
        match = re.search(rf"(?ms)^{start}\n.*?(?=^{end}\n)", text)
        if match is None:
            raise ValueError(f"Missing robust contract section: {start}")
        return match.group(0)
    result = f'''{text.splitlines()[0]}

OBJECTIVE
Return one deterministic continuous cross-sectional factor from entrypoint(panel).
The output ranks securities by their future relative returns. Use trailing data only.
The starting pool has {n_seeds} factors ({pool}). Seek different mechanisms, not only
different windows of the same signal. No learnable model or external I/O is allowed.

{section("INPUT", "OUTPUT")}{section("OUTPUT", "FITNESS")}
ROBUST FITNESS
fitness = 100 * (equal-weight mean of evolution-quarter RankIC minus 0.5 * sample
standard deviation of quarter RankIC) minus 0.0025 * actual annual B1 turnover.
Target: cumulative market-beta-residual forward return over 10 bars, using a trailing
250-bar beta with lag. Signal at close t executes at open t+1 and first earns the
open(t+1) to open(t+2) move. The forward target follows the same execution lag.
All 24 evolution quarters are required. Each needs at least
{manifest['min_ic_observations_per_block']} finite IC observations and mean universe
coverage at least {manifest['min_coverage_per_block']:.0%}. At least
{manifest['min_valid_ic_fraction_per_block']:.0%} of the block IC observations must be finite.
Missing quarters are invalid.
Only frozen evolution blocks contribute to the reported metrics.
Prices preceding a block can provide causal warmup. Each block is purged at both ends.

B1 BOOK AND METRICS
Top-10/drop-1, rebalance every 10 hourly bars, fee 0.0003 on each trade side.
Each quarter starts with cash=1 and requests fee-paid liquidation at its end. Idle cash earns zero.
An entry is limited by 20% current NAV and the lagged ADV allowance in rubles;
the latter does not grow automatically with NAV. An exit requires available open.
Unavailable exits remain open at their marked value. They are never sold fictitiously.
Close orders retry on each supplied settlement bar; an unfinished exit is reported explicitly.
Initial entry fees are included. Turnover uses traded notional / pre-bar current NAV.
Annualization is 2458 bars/year. Sharpe uses raw net returns and sample standard deviation;
Sortino uses raw mean return / RMS negative returns over all bars. Calmar uses a 0.01
drawdown denominator floor. Concatenated block paths are reset diagnostics, not a
continuous investable history. B2 and recency metrics are disabled; sentinels are not results.
Axes use fixed scaling: horizon/40, (lag-1 autocorrelation+1)/2, and style correlation.
They are not independent empirical quantiles. VWAP inconsistent with low/high is masked.

ADMISSION AND FINAL TEST
Fit signs only on the 24 evolution quarters. Admission is on eight separate quarters
before 2022: positive IC in at least 5/8, positive pair means in at least 21/28,
positive mean block B1 PnL with at least 4/8 positive blocks. Use blockwise hourly
Newey-West with {manifest['selection_hourly_hac_lags']} lags and session-average Newey-West
with {manifest['selection_session_hac_lags']} lags; keep the larger one-sided p-value.
Apply BH FDR q={manifest['selection_fdr_q']:.2f} counting all stored tried programs.
The 28 overlapping pairs are a stability check, not independent samples or retrained CPCV.
Deduplicate exact source, rank survivors by the 10th percentile of pair IC, then apply
absolute rank-signature correlation <=0.85 and two prefix checks. Keep at most 32 factors.
No legacy AST-clone rejection or recency objective is promised in this robust branch.
Freeze membership, signs and equal rank weights before the single continuous 2023-2024 test.
No selection thresholds may be tuned to that test; 2025+ stays locked. If none pass, keep cash.

{section("HELPERS", "CONSTRAINTS")}{section("CONSTRAINTS", "HINTS")}
FROZEN DEVELOPMENT PROTOCOL
{json.dumps(_evolution_prompt_manifest(manifest))}
'''
    if fitness_book == 'b2':
        result = result.replace('actual annual B1 turnover', 'actual annual B2 turnover').replace('block B1 PnL', 'block B2 PnL')
        a, b = result.index('B1 BOOK AND METRICS'), result.index('ADMISSION AND FINAL TEST')
        result = result[:a] + '''B2 BOOK AND METRICS
Three upper and three lower tail members, up to two replacements per side every 10 bars.
Joint dollar/beta-neutral projection within membership; target gross <=1, max absolute weight 20%.
Betas and scores precede execution; only availability of the current open is observed at the fill.
The projection may change individual signs. Between membership changes weights drift.
Each purged quarter starts flat and requests actual fee-paid liquidation. An unavailable
exit remains open at its marked value; retry on each supplied settlement bar. Unfinished
exits are reported explicitly, never sold fictitiously. Fees are 0.0003 per traded side and
reduce both NAV and subsequent allocations. Cash earns zero; borrowing costs, short
availability, slippage and ADV participation limits are not modeled in this B2 convention.
Annualization is 2458 bars/year. Sharpe uses raw net returns and sample SD; Sortino uses
mean / RMS negative returns over all bars. Calmar floors its drawdown denominator at 0.01.
Concatenated block paths are reset diagnostics, not a continuous investable history.
The ordinary net_pnl/sharpe/sortino/calmar/mdd/turnover fields now describe B2.
Only documented B2 aliases are calculated; recency and realized-beta sentinels are not results.
Axes keep fixed scaling: horizon/40, (lag-1 autocorrelation+1)/2, style correlation.

''' + result[b:]
    if 'execution' in manifest:
        if fitness_book != 'b2':raise ValueError('Intraday study requires B2')
        cfg=manifest['execution']
        result=result.replace('forward return over 10 bars',f"forward return over {manifest['horizon_bars']} bars")
        result=result.replace('up to two replacements per side every 10 bars',
                              f"up to {cfg['n_drop']} membership replacements per side every {cfg['rebalance_every']} trading bars")
        result=result.replace('Between membership changes weights drift.',
            f"Between membership changes weights drift. Entry requires top/bottom {cfg['top_k']}; "
            f"keep an existing member within the best/worst {cfg['top_k']+cfg['rank_buffer']} ranks "
            "unless it crosses into the opposite entry tail. A membership replacement may trade all "
            "weights after projection. There is no forced end-of-day close; positions and cash carry overnight.")
        result=result.replace('positive mean block B2 PnL with at least 4/8 positive blocks.',
            f"positive mean block B2 PnL with at least 4/8 positive blocks, both at fee "
            f"{cfg['fee']} and the fixed stress fee {manifest['selection_stress_fee']}. "
            "These are economic filters, not a statistical PnL significance test. Borrow fees are excluded in both cases.")
    if manifest.get('execution',{}).get('suspension_policy') == 'partial':
        result += """
PARTIAL EXECUTION
An unavailable holding is frozen at its marked signed notional. Other available
holdings rebalance. Its gross exposure consumes the risk budget. Joint dollar/beta
neutrality is attempted for the combined portfolio, but may be infeasible under
caps: residuals are reported. A stale frozen beta uses only its last causal estimate.
Frozen names are outside the executable tail membership and can temporarily
increase the total holding count. Resume trading at the next scheduled open.
"""
    if manifest.get('execution',{}).get('weighting') == 'signal':
        result = result.replace('The output ranks securities by their future relative returns.',
                                'The output encodes relative return conviction, including its magnitude.')
        result = result.replace('Between membership changes weights drift.',
                                'Recompute magnitude weights on every scheduled rebalance, even with unchanged membership.')
        result += """
SIGNAL MAGNITUDE ALLOCATION
Within the retained top/bottom membership use centered raw alpha values, project
out the constant and lagged beta exposures, then normalize L1 gross to at most one
and enforce the 20% cap by a common scaling. Projection can change signs and ratios.
Common scaling preserves relative projected magnitudes; equal +/-1 membership
scores and an additional final rank transform are NOT used. Avoid an unnecessary
final RANK: intermediate ranks are allowed. Output units must have economic meaning.
A constant or fully risk-explained cross-section produces cash. The ensemble equally
averages cross-sectionally centered, mean-absolute-normalized raw components.
Fitness REMAINS RankIC with actual turnover penalty: it does not reward amplitude
calibration directly. Better portfolio performance is an empirical hypothesis.
"""
    result = re.sub(r"(?ms)^ADMISSION AND FINAL TEST\n.*?(?=^HELPERS\n)", "", result)
    return result


def _robust_metrics(text: str, fitness_book: str = "b1") -> str:
    """Keep schema compatibility while making every changed metric label accurate."""
    import yaml
    card = yaml.safe_load(text)
    specs = card["specs"]
    descriptions = {
        "fitness": "100*(equal-quarter mean RankIC - 0.5*sample SD of quarter RankIC) - 0.0025*actual annual B1 turnover; all 24 frozen evolution quarters required",
        "fitness_core": "100*(equal-quarter mean RankIC - 0.5*sample SD of quarter RankIC), before turnover regularization",
        "sharpe": "Raw B1 net-return mean / sample SD, annualized with sqrt(2458), across reset evolution blocks; not excess over RUONIA",
        "sortino": "Raw B1 net-return mean / RMS of negative returns across all bars, annualized with sqrt(2458)",
        "calmar": "B1 annualized compound return / max(maximum drawdown, 0.01), across reset blocks",
        "mdd": "Maximum drawdown of the concatenated diagnostic B1 block path, including initial capital 1",
        "ulcer": "RMS drawdown of the diagnostic B1 block path relative to peaks including initial capital 1",
        "net_pnl": "Compound net B1 return across reset evolution quarters including entry/exit fees; not a continuous investment",
        "rank_ic": "Equal-weight mean of the 24 quarter mean cross-sectional Spearman IC values",
        "ic": "Compatibility alias for equal-quarter mean RankIC in robust mode, not Pearson IC",
        "signal_turnover_ann": "Compatibility alias: actual B1 traded notional / pre-bar NAV, mean times 2458; includes block entries and exits",
        "turnover_ann": "Actual B1 traded notional / pre-bar NAV, mean times 2458; includes block entries and exits",
        "turnover_reg": "0.0025 times actual annual B1 turnover; a fitness regularizer, not a second subtraction of trading fees from PnL",
        "style_max_corr": "Maximum mean absolute cross-sectional Spearman correlation with momentum, reversal, volatility and value anchors, clipped to [0,1]",
        "style_max_corr_raw": "Maximum mean absolute cross-sectional Spearman correlation with the four style anchors",
        "ic_decay_horizon": "Raw IC decay horizon divided by 40 and clipped to [0,1]; fixed scaling",
        "factor_autocorr": "(Raw lag-1 rank autocorrelation + 1)/2 clipped to [0,1]; fixed scaling",
        "ic_tstat": "Unadjusted training IC diagnostic on evolution blocks",
        "selection_pnl": "Diagnostic compounded B1 net return minus pre-bar invested fraction times market return, across reset blocks",
        "coverage": "Mean fraction of the liquid universe with a finite factor on evolution bars; each quarter also must average >=50%",
        "fitness_book": "1: robust fitness regularizes the actual B1 book turnover",
    }
    for key, description in descriptions.items():
        specs[key]["description"] = description
    for key in specs:
        if key.startswith("b2_") or key in {"rank_icir_recency", "martin_recency", "clone_rejected"}:
            specs[key]["description"] = "Not evaluated in robust evolution; compatibility sentinel only"
            specs[key]["include_in_prompts"] = False
    if fitness_book == "b2":
        for key in descriptions:
            specs[key]["description"] = specs[key]["description"].replace("B1", "B2")
        specs["fitness_book"]["description"] = "2: robust fitness regularizes actual B2 turnover"
        specs["selection_pnl"]["description"] = "B2 net PnL alias; no additional market subtraction"
        for key, description in {
            "b2_ok": "1 if the B2 simulation succeeded; 0 for an invalid candidate",
            "b2_net_pnl": "Alias of net_pnl for the actual B2 book",
            "b2_sharpe": "Alias of sharpe for the actual B2 book",
            "b2_mdd": "Alias of mdd for the actual B2 book",
            "b2_turnover_ann": "Alias of actual B2 turnover_ann",
            "b2_signal_retention": "Mean norm of projected membership signal / original norm",
        }.items():
            specs[key]["description"] = description
            specs[key]["include_in_prompts"] = True
    return yaml.safe_dump(card, sort_keys=False, allow_unicode=True)


def _contourize(text: str, contour: str) -> str:
    """Часовые замены с обязательным попаданием ровно один раз."""
    if contour != "intraday_hour":
        return text
    for old, new in _HOURLY_SUBS:
        n = text.count(old)
        if n != 1:
            raise SystemExit(
                f"часовая адаптация контракта: строка {old[:60]!r} встречается {n} раз, "
                "ожидался ровно один. Исходник task_description.txt разошёлся с таблицей "
                "_HOURLY_SUBS в scripts/build_run_contract.py — обновите таблицу.")
        text = text.replace(old, new, 1)
    return text


def _assert_contour_wording(text: str, contour: str, what: str) -> None:
    """Последняя проверка: в часовом тексте не осталось дневных формулировок."""
    if contour != "intraday_hour":
        return
    hits = sorted({w for w in _HOURLY_FORBIDDEN if w in text})
    if hits:
        raise SystemExit(
            f"{what}: в часовом контракте остались дневные формулировки {hits}. "
            "Контур сравнивает формулы с часовой сеткой, и модель-мутатор читает только "
            "этот текст; расхождение уводит поиск на дневной масштаб.")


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


_INTRADAY_NOTE = """
DATA CONTOUR: intraday_hour. The panel bars are HOURLY (MOEX main session, bar start
hours 09..18, ~10 bars per trading day; history 2013+). Column `ret` is the TOTAL-RETURN
open-to-open hourly return: together with the standard execution lag this means a signal
computed at the close of hour h is executed at the OPEN of hour h+1 (3 bp commission per
side) and first earns the open(h+1)->open(h+2) return. All rolling windows are counted in
BARS of this hourly grid: 250 bars is about five trading weeks, not a year. Overnight and
weekend gaps live in the first bar of each day. Intraday mechanisms (liquidity, momentum
and reversal at hour scale, time-of-day structure, overnight gaps) are in scope.
A rolling window longer than one trading year (2458 bars) is rejected at selection: on a
ten-year fit span such a window leaves a handful of independent observations while making
the factor look maximally stable, and stability measured that way is an artifact.
"""


def build_contract(*, fitness: str, pool: str, out: Path, src: Path,
                   fitness_book: str = "b1", contour: str = "daily") -> dict:
    """Build the problem directory and return its manifest (also written as BUILD_INFO.json)."""
    src, out = Path(src), Path(out)
    if contour not in ("daily", "intraday_hour"):
        raise SystemExit(f"--contour {contour!r}: допустимы daily и intraday_hour")

    # 1. fitness vocabulary, read out of the source validator
    valid = _valid_fitness(src / "validate.py")
    metrics_fit = _metrics_fit(src, contour)
    for name, table in (("FITNESS_TEXT", _fitness_texts(src, contour)),
                        ("METRICS_FIT", metrics_fit)):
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
    m = re.search(r"(?ms)^FITNESS\n(.*?)(?=^Selection later applies)", t)
    if not m:
        raise SystemExit("task_description.txt: FITNESS anchor missing")
    body = fitness_text(fitness, fitness_book, src=src, contour=contour)
    t = t[:m.start(1)] + body + t[m.end(1):]
    # Секция HELPERS целиком пересобирается из настоящих сигнатур: от строки-заголовка
    # до строки elementwise включительно. Оба якоря обязаны найтись ровно один раз.
    if HELPERS_BLOCK_START not in t or HELPERS_LINE_OLD not in t:
        raise SystemExit("task_description.txt: HELPERS anchor missing "
                         f"({HELPERS_BLOCK_START.strip()!r} / {HELPERS_LINE_OLD.strip()!r})")
    a = t.index(HELPERS_BLOCK_START)
    b = t.index(HELPERS_LINE_OLD, a) + len(HELPERS_LINE_OLD)
    t = t[:a] + _helpers_block(src) + t[b:]
    title, sep, rest = t.partition("\n")
    if not sep:
        raise SystemExit("task_description.txt: title line missing")
    t = (title + "\n"
         + f"\nYou start from a pool of {n_seeds} published factors ({pool}). "
           "Copying or re-weighting\na pool member scores nothing (clone gates collapse "
           "the family). Improve the MECHANISM.\n"
         + (_INTRADAY_NOTE if contour == "intraday_hour" else "")
         + rest)
    # Часовые замены идут ПОСЛЕ подстановки секции FITNESS и врезки контура, чтобы
    # проверка ниже видела текст ровно в том виде, в каком его прочитает модель.
    t = _contourize(t, contour)
    _assert_contour_wording(t, contour, "task_description.txt")
    if __import__("os").environ.get("ALPHA_ROBUST_PROTOCOL") == "1":
        from foundation.development_protocol import load_manifest
        robust = load_manifest()
        t = _robust_task(t, robust, n_seeds, pool, fitness_book)
    (out / "task_description.txt").write_text(t)

    # 9. metrics.yaml: описание приспособленности выбранного варианта
    y_src = src / "metrics.yaml"
    if not y_src.is_file():
        raise SystemExit(f"metrics.yaml not found in {src}")
    y = y_src.read_text()
    desc = metrics_fit[fitness]
    y, n_sub = re.subn(r'(?m)^(  fitness:\n    description: ).*$',
                       lambda mo: mo.group(1) + desc, y, count=1)
    if n_sub != 1:
        raise SystemExit("metrics.yaml: fitness description anchor missing")
    y = _contourize_yaml(y, contour)
    _assert_contour_wording(y, contour, "metrics.yaml")
    if __import__("os").environ.get("ALPHA_ROBUST_PROTOCOL") == "1":
        y = _robust_metrics(y, fitness_book)
    (out / "metrics.yaml").write_text(y)

    # 10. manifest
    manifest = {
        "builder": "scripts/build_run_contract.py",
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fitness": fitness,
        "fitness_book": fitness_book,
        "contour": contour,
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
    if os.environ.get("ALPHA_ROBUST_PROTOCOL") == "1":
        manifest["robust_protocol_sha256"] = robust["sha256"]
        manifest["sha256"]["task_description.txt"] = _sha256(out / "task_description.txt")
        manifest["sha256"]["metrics.yaml"] = _sha256(out / "metrics.yaml")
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
    ap.add_argument("--fitness-book", choices=["b1", "b2"], default="b1",
                    help="книга, с которой приспособленность берёт числа: b1 (по умолчанию, "
                         "long-only top-k/drop-n) или b2 (бета-нейтральная, Э-4). Осмыслен "
                         f"только для {', '.join(BOOK_B2_ONLY)}: остальные формулы считаются "
                         "по рангам и книжной величины не содержат")
    ap.add_argument("--contour", choices=["daily", "intraday_hour"], default="daily",
                    help="контур данных: daily (по умолчанию) или intraday_hour (часовая "
                         "панель, тайминг по опенам; в task_description добавляется "
                         "абзац о часовых барах)")
    a = ap.parse_args()
    man = build_contract(fitness=a.fitness, pool=a.seeds, out=Path(a.out),
                         src=Path(a.src), fitness_book=a.fitness_book, contour=a.contour)
    print(f"OK: {a.out} (fitness={man['fitness']} на книге {man['fitness_book']}, "
          f"pool={man['pool']}, {man['n_seeds']} seeds symlinked, ops embedded)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
