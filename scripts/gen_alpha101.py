"""Generate the Alpha101 seed pool from Kakushadze (2016), arXiv:1601.00991 (Appendix A).

Emits one `entrypoint(panel) -> wide (begin x secid)` seed file per formula into
`src/seed_pools/alpha101/` (NOT `initial_programs/`, which would auto-activate them as live
evolution seeds). 82 of the 101 formulas are computable on the MOEX OHLCV+vwap+adv panel; the
remaining 19 need fields absent from the panel (18 industry-neutralised + 1 market-cap) and are
emitted as documented `inapplicable-missing-field` stubs (Task 3).

Porting rules (paper glossary, Appendix A.2/A.3):
  rank -> helper.RANK (cross-sectional per bar); delay -> helper.SHIFT; delta -> helper.DELTA;
  correlation -> helper.TS_CORR; covariance -> seed_pools.ops.COVARIANCE; scale -> helper.SCALE;
  signedpower -> seed_pools.ops.SIGNEDPOWER; decay_linear -> helper.DECAYLINEAR;
  ts_min/ts_max/min/max -> helper.TS_MIN/TS_MAX (min/max in Alpha101 are TIME-SERIES);
  ts_argmax/ts_argmin -> helper.TS_ARGMAX/TS_ARGMIN; ts_rank -> helper.TS_RANK;
  sum -> helper.TS_SUM; product -> seed_pools.ops.PRODUCT; stddev -> helper.TS_STD;
  greater/less pair (elementwise max/min) -> seed_pools.ops.GREATER/LESS;
  returns = close.pct_change(); vwap = panel['vwap']; adv{d} = TS_MEAN(panel['value'], d)
  (value = ruble dollar-volume, NOT the panel's `turnover` ratio).
Non-integer window args are floored (glossary: "non-integer d is converted to floor(d)").
Correlation windows < 5 are inlined as `x.rolling(w, min_periods=w).corr(y)` because the shared
TS_CORR floors min_periods at 5 (pandas raises when min_periods > window); still trailing/causal.

Run:  PYTHONPATH=src .venv/bin/python scripts/gen_alpha101.py [--smoke N]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POOL_DIR = ROOT / "src" / "seed_pools" / "alpha101"

# Operators available for import, split by source module (used to auto-derive import lines).
HELPER_OPS = (
    "RANK", "ZSCORE", "SCALE", "TS_MEAN", "TS_STD", "TS_SKEW", "TS_MAX", "TS_MIN", "TS_SUM",
    "TS_RANK", "TS_ARGMAX", "TS_ARGMIN", "EMA", "DELTA", "SHIFT", "DECAYLINEAR", "REGBETA",
    "CORR", "TS_CORR", "SIGN", "LOG",
)
OPS_OPS = (
    "COVARIANCE", "SIGNEDPOWER", "PRODUCT", "SLOPE_T", "RSQUARE_T", "RESI_T", "QUANTILE",
    "GREATER", "LESS", "IMAX", "IMIN", "SMA_CN", "WMA_CN", "COUNT", "SUMIF", "HIGHDAY",
    "LOWDAY", "REGRESI",
)

# Panel column -> (extraction source line, Russian gloss). Keeps every seed's field access
# byte-identical and self-documenting.
FIELDS: dict[str, tuple[str, str]] = {
    "o": ('o = panel["open"].unstack("secid")', "цены открытия"),
    "c": ('c = panel["close"].unstack("secid")', "цены закрытия"),
    "h": ('h = panel["high"].unstack("secid")', "внутридневные максимумы"),
    "lo": ('lo = panel["low"].unstack("secid")', "внутридневные минимумы"),
    "v": ('v = panel["volume"].unstack("secid")', "объёмы в штуках"),
    "vw": ('vw = panel["vwap"].unstack("secid")', "средневзвешенная цена дня (vwap)"),
    "val": ('val = panel["value"].unstack("secid")', "рублёвый оборот дня (база для adv)"),
}

# Emitted only into seeds that use the ternary `cond ? a : b`.
_ITE_SRC = (
    "def _ite(cond, a, b):\n"
    '    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""\n'
    "    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),\n"
    "                        index=cond.index, columns=cond.columns)"
)

# Static-gate self-check: superset of the two production gates (gigaevo DANGEROUS_PATTERNS,
# IGNORECASE, and factor_research.leakcheck.LOOKAHEAD_PATTERNS). Generation fails loud rather
# than writing a seed that would trip either gate downstream.
_DANGEROUS_PATTERNS = (
    r"\bimport\s+os\b", r"\bimport\s+subprocess\b", r"\bimport\s+sys\b", r"\bimport\s+shutil\b",
    r"\bimport\s+glob\b", r"\bimport\s+socket\b", r"\bimport\s+urllib\b", r"\bimport\s+requests\b",
    r"\bimport\s+pickle\b", r"\bimportlib\b", r"\b__import__\s*\(", r"\beval\s*\(", r"\bexec\s*\(",
    r"\bopen\s*\(", r"\bfile\s*\(", r"\binput\s*\(", r"\braw_input\s*\(",
    r"\.shift\s*\(\s*-", r"pct_change\s*\(\s*-", r"\.diff\s*\(\s*-", r"shift\s*\(\s*periods\s*=\s*-",
    r"\bSHIFT\s*\([^)]*,\s*-", r"\bDELTA\s*\([^)]*,\s*-", r"\.bfill\s*\(", r"backfill",
    r"method\s*=\s*['\"]bfill['\"]", r"\.interpolate\s*\(", r"center\s*=\s*True",
    r"\[\s*::\s*-1\s*\]", r"sort_index\s*\([^)]*ascending\s*=\s*False",
    r"read_parquet", r"read_csv", r"read_pickle", r"read_hdf", r"load_panel", r"panel_loader",
    r"(?:from|import)\s+foundation\b", r"foundation\.", r"(?:from|import)\s+splits\b", r"\bpathlib\b",
    r"['\"]20[2-3]\d-\d{2}-\d{2}['\"]", r"Timestamp\s*\(\s*['\"]20[2-3]\d",
)

# ---------------------------------------------------------------------------------------------
# Formula table. Each record: number, verbatim paper formula (docstring), Data line, the panel
# fields to extract, intermediate body lines (pre), the return expression (ret), a Russian gloss.
# Computable formulas only; the 19 inapplicable stubs live in STUBS (Task 3).
# ---------------------------------------------------------------------------------------------
FORMULAS: list[dict] = [
    {"num": 1, "fields": "c", "data": "close (returns=close.pct_change())",
     "formula": "(rank(Ts_ArgMax(SignedPower(((returns < 0) ? stddev(returns, 20) : close), 2.), 5)) - 0.5)",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "base = _ite(r < 0, TS_STD(r, 20), c)  # при r<0 берём 20-дн. волатильность, иначе close",
             "sp = SIGNEDPOWER(base, 2.0)  # знаковая степень 2"],
     "ret": "RANK(TS_ARGMAX(sp, 5)) - 0.5",
     "gloss": "ранг дня максимума знак-квадрата за 5 дней, центрируем на 0"},
    {"num": 2, "fields": "o c v", "data": "open, close, volume",
     "formula": "(-1 * correlation(rank(delta(log(volume), 2)), rank(((close - open) / open)), 6))",
     "pre": ["a = RANK(DELTA(LOG(v), 2))  # ранг 2-дн. изменения лог-объёма",
             "b = RANK((c - o) / o)  # ранг внутридневной доходности"],
     "ret": "-1.0 * TS_CORR(a, b, 6)",
     "gloss": "минус 6-дн. корреляция рангов объёма и доходности"},
    {"num": 3, "fields": "o v", "data": "open, volume",
     "formula": "(-1 * correlation(rank(open), rank(volume), 10))",
     "pre": [], "ret": "-1.0 * TS_CORR(RANK(o), RANK(v), 10)",
     "gloss": "минус 10-дн. корреляция рангов открытия и объёма"},
    {"num": 4, "fields": "lo", "data": "low",
     "formula": "(-1 * Ts_Rank(rank(low), 9))",
     "pre": [], "ret": "-1.0 * TS_RANK(RANK(lo), 9)",
     "gloss": "минус 9-дн. ts_rank ранга минимума (реверсал)"},
    {"num": 5, "fields": "o c vw", "data": "open, close, vwap",
     "formula": "(rank((open - (sum(vwap, 10) / 10))) * (-1 * abs(rank((close - vwap)))))",
     "pre": ["p1 = RANK(o - TS_SUM(vw, 10) / 10)  # ранг отклонения открытия от 10-дн. среднего vwap",
             "p2 = -1.0 * np.abs(RANK(c - vw))  # минус модуль ранга (close-vwap)"],
     "ret": "p1 * p2",
     "gloss": "давление открытия против vwap и позиция close к vwap"},
    {"num": 6, "fields": "o v", "data": "open, volume",
     "formula": "(-1 * correlation(open, volume, 10))",
     "pre": [], "ret": "-1.0 * TS_CORR(o, v, 10)",
     "gloss": "минус 10-дн. корреляция цены открытия и объёма"},
    {"num": 7, "fields": "c v val", "data": "close, volume, value (adv20)",
     "formula": "((adv20 < volume) ? ((-1 * ts_rank(abs(delta(close, 7)), 60)) * sign(delta(close, 7))) : (-1 * 1))",
     "pre": ["adv20 = TS_MEAN(val, 20)  # средний рублёвый оборот за 20 дней (adv20)",
             "tval = (-1.0 * TS_RANK(np.abs(DELTA(c, 7)), 60)) * SIGN(DELTA(c, 7))  # ветка при adv20<volume"],
     "ret": "_ite(adv20 < v, tval, -1.0)",
     "gloss": "по знаку 7-дн. изменения close при высоком обороте, иначе -1"},
    {"num": 8, "fields": "o c", "data": "open, close (returns)",
     "formula": "(-1 * rank(((sum(open, 5) * sum(returns, 5)) - delay((sum(open, 5) * sum(returns, 5)), 10))))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "s = TS_SUM(o, 5) * TS_SUM(r, 5)  # произведение 5-дн. сумм открытия и доходности"],
     "ret": "-1.0 * RANK(s - SHIFT(s, 10))",
     "gloss": "минус ранг 10-дн. изменения импульса"},
    {"num": 9, "fields": "c", "data": "close",
     "formula": "((0 < ts_min(delta(close, 1), 5)) ? delta(close, 1) : ((ts_max(delta(close, 1), 5) < 0) ? delta(close, 1) : (-1 * delta(close, 1))))",
     "pre": ["d1 = DELTA(c, 1)  # дневное изменение close",
             "inner = _ite(TS_MAX(d1, 5) < 0, d1, -1.0 * d1)  # тренд при 5-дн. max<0, иначе реверсал"],
     "ret": "_ite(0 < TS_MIN(d1, 5), d1, inner)",
     "gloss": "условный momentum/реверсал по знаку 5-дн. экстремумов изменения"},
    {"num": 10, "fields": "c", "data": "close",
     "formula": "rank(((0 < ts_min(delta(close, 1), 4)) ? delta(close, 1) : ((ts_max(delta(close, 1), 4) < 0) ? delta(close, 1) : (-1 * delta(close, 1)))))",
     "pre": ["d1 = DELTA(c, 1)  # дневное изменение close",
             "inner = _ite(TS_MAX(d1, 4) < 0, d1, -1.0 * d1)  # тренд при 4-дн. max<0, иначе реверсал"],
     "ret": "RANK(_ite(0 < TS_MIN(d1, 4), d1, inner))",
     "gloss": "ранг условного momentum/реверсала (окно 4)"},
    {"num": 11, "fields": "c v vw", "data": "close, volume, vwap",
     "formula": "((rank(ts_max((vwap - close), 3)) + rank(ts_min((vwap - close), 3))) * rank(delta(volume, 3)))",
     "pre": ["x = vw - c  # спред vwap-close"],
     "ret": "(RANK(TS_MAX(x, 3)) + RANK(TS_MIN(x, 3))) * RANK(DELTA(v, 3))",
     "gloss": "диапазон спреда vwap-close, взвешенный изменением объёма"},
    {"num": 12, "fields": "c v", "data": "close, volume",
     "formula": "(sign(delta(volume, 1)) * (-1 * delta(close, 1)))",
     "pre": [], "ret": "SIGN(DELTA(v, 1)) * (-1.0 * DELTA(c, 1))",
     "gloss": "реверсал цены, включаемый знаком изменения объёма"},
    {"num": 13, "fields": "c v", "data": "close, volume",
     "formula": "(-1 * rank(covariance(rank(close), rank(volume), 5)))",
     "pre": [], "ret": "-1.0 * RANK(COVARIANCE(RANK(c), RANK(v), 5))",
     "gloss": "минус ранг 5-дн. ковариации рангов close и объёма"},
    {"num": 14, "fields": "o c v", "data": "open, close (returns), volume",
     "formula": "((-1 * rank(delta(returns, 3))) * correlation(open, volume, 10))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)"],
     "ret": "(-1.0 * RANK(DELTA(r, 3))) * TS_CORR(o, v, 10)",
     "gloss": "изменение доходности × корреляция открытия и объёма"},
    {"num": 15, "fields": "h v", "data": "high, volume",
     "formula": "(-1 * sum(rank(correlation(rank(high), rank(volume), 3)), 3))",
     "pre": ["rh = RANK(h)  # ранг максимума",
             "rv = RANK(v)  # ранг объёма",
             "corr3 = rh.rolling(3, min_periods=3).corr(rv, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)"],
     "ret": "-1.0 * TS_SUM(RANK(corr3), 3)",
     "gloss": "минус 3-дн. сумма рангов корреляции high и объёма"},
    {"num": 16, "fields": "h v", "data": "high, volume",
     "formula": "(-1 * rank(covariance(rank(high), rank(volume), 5)))",
     "pre": [], "ret": "-1.0 * RANK(COVARIANCE(RANK(h), RANK(v), 5))",
     "gloss": "минус ранг 5-дн. ковариации рангов high и объёма"},
    {"num": 17, "fields": "c v val", "data": "close, volume, value (adv20)",
     "formula": "(((-1 * rank(ts_rank(close, 10))) * rank(delta(delta(close, 1), 1))) * rank(ts_rank((volume / adv20), 5)))",
     "pre": ["adv20 = TS_MEAN(val, 20)  # средний оборот",
             "p1 = -1.0 * RANK(TS_RANK(c, 10))  # минус позиция close за 10 дней",
             "p2 = RANK(DELTA(DELTA(c, 1), 1))  # ранг второй разности close",
             "p3 = RANK(TS_RANK(v / adv20, 5))  # ранг всплеска относительного объёма"],
     "ret": "p1 * p2 * p3",
     "gloss": "комбо позиции close, ускорения цены и всплеска объёма"},
    {"num": 18, "fields": "o c", "data": "open, close",
     "formula": "(-1 * rank(((stddev(abs((close - open)), 5) + (close - open)) + correlation(close, open, 10))))",
     "pre": ["diff = c - o  # тело свечи"],
     "ret": "-1.0 * RANK(TS_STD(np.abs(diff), 5) + diff + TS_CORR(c, o, 10))",
     "gloss": "минус ранг волатильности тела свечи и корреляции close/open"},
    {"num": 19, "fields": "c", "data": "close (returns)",
     "formula": "((-1 * sign(((close - delay(close, 7)) + delta(close, 7)))) * (1 + rank((1 + sum(returns, 250)))))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "s = SIGN((c - SHIFT(c, 7)) + DELTA(c, 7))  # знак 7-дн. импульса"],
     "ret": "(-1.0 * s) * (1.0 + RANK(1.0 + TS_SUM(r, 250)))",
     "gloss": "знак 7-дн. импульса × ранг годовой доходности"},
    {"num": 20, "fields": "o c h lo", "data": "open, close, high, low",
     "formula": "(((-1 * rank((open - delay(high, 1)))) * rank((open - delay(close, 1)))) * rank((open - delay(low, 1))))",
     "pre": [], "ret": "(-1.0 * RANK(o - SHIFT(h, 1))) * RANK(o - SHIFT(c, 1)) * RANK(o - SHIFT(lo, 1))",
     "gloss": "гэп открытия против вчерашних high/close/low"},
    {"num": 21, "fields": "c v val", "data": "close, volume, value (adv20)",
     "formula": "((((sum(close, 8) / 8) + stddev(close, 8)) < (sum(close, 2) / 2)) ? (-1 * 1) : (((sum(close, 2) / 2) < ((sum(close, 8) / 8) - stddev(close, 8))) ? 1 : (((1 < (volume / adv20)) || ((volume / adv20) == 1)) ? 1 : (-1 * 1))))",
     "pre": ["adv20 = TS_MEAN(val, 20)  # средний оборот",
             "ma8 = TS_SUM(c, 8) / 8  # 8-дн. среднее close",
             "sd8 = TS_STD(c, 8)  # 8-дн. волатильность close",
             "ma2 = TS_SUM(c, 2) / 2  # 2-дн. среднее close",
             "vr = v / adv20  # относительный объём",
             "c1 = (ma8 + sd8) < ma2  # верх канала пробит вверх",
             "c2 = ma2 < (ma8 - sd8)  # низ канала пробит вниз",
             "c3 = (1.0 < vr) | (vr == 1)  # объём не ниже среднего",
             "inner2 = _ite(c3, 1.0, -1.0)",
             "inner1 = _ite(c2, 1.0, inner2)"],
     "ret": "_ite(c1, -1.0, inner1)",
     "gloss": "контртрендовый сигнал по каналу среднее±σ и всплеску объёма"},
    {"num": 22, "fields": "c h v", "data": "close, high, volume",
     "formula": "(-1 * (delta(correlation(high, volume, 5), 5) * rank(stddev(close, 20))))",
     "pre": [], "ret": "-1.0 * (DELTA(TS_CORR(h, v, 5), 5) * RANK(TS_STD(c, 20)))",
     "gloss": "минус изменение корреляции high/volume × ранг волатильности"},
    {"num": 23, "fields": "h", "data": "high",
     "formula": "(((sum(high, 20) / 20) < high) ? (-1 * delta(high, 2)) : 0)",
     "pre": ["cond = (TS_SUM(h, 20) / 20) < h  # high выше 20-дн. среднего"],
     "ret": "_ite(cond, -1.0 * DELTA(h, 2), 0.0)",
     "gloss": "реверсал high при пробое 20-дн. среднего, иначе 0"},
    {"num": 24, "fields": "c", "data": "close",
     "formula": "((((delta((sum(close, 100) / 100), 100) / delay(close, 100)) < 0.05) || ((delta((sum(close, 100) / 100), 100) / delay(close, 100)) == 0.05)) ? (-1 * (close - ts_min(close, 100))) : (-1 * delta(close, 3)))",
     "pre": ["ma100 = TS_SUM(c, 100) / 100  # 100-дн. среднее close",
             "metric = DELTA(ma100, 100) / SHIFT(c, 100)  # нормированный 100-дн. дрейф среднего",
             "cond = (metric < 0.05) | (metric == 0.05)"],
     "ret": "_ite(cond, -1.0 * (c - TS_MIN(c, 100)), -1.0 * DELTA(c, 3))",
     "gloss": "смена режима: реверсал к 100-дн. минимуму или короткий реверсал"},
    {"num": 25, "fields": "c h vw val", "data": "close, high, vwap, value (adv20)",
     "formula": "rank(((((-1 * returns) * adv20) * vwap) * (high - close)))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "adv20 = TS_MEAN(val, 20)  # средний оборот"],
     "ret": "RANK(((-1.0 * r) * adv20 * vw) * (h - c))",
     "gloss": "ранг взвешенного оборотом реверсала к вершине дня"},
    {"num": 26, "fields": "h v", "data": "high, volume",
     "formula": "(-1 * ts_max(correlation(ts_rank(volume, 5), ts_rank(high, 5), 5), 3))",
     "pre": [], "ret": "-1.0 * TS_MAX(TS_CORR(TS_RANK(v, 5), TS_RANK(h, 5), 5), 3)",
     "gloss": "минус 3-дн. максимум корреляции ts_rank объёма и high"},
    {"num": 27, "fields": "v vw", "data": "volume, vwap",
     "formula": "((0.5 < rank((sum(correlation(rank(volume), rank(vwap), 6), 2) / 2.0))) ? (-1 * 1) : 1)",
     "pre": ["metric = RANK(TS_SUM(TS_CORR(RANK(v), RANK(vw), 6), 2) / 2.0)  # сглаженная корреляция объём/vwap"],
     "ret": "_ite(0.5 < metric, -1.0, 1.0)",
     "gloss": "знак сигнала по силе корреляции объёма и vwap"},
    {"num": 28, "fields": "c h lo val", "data": "close, high, low, value (adv20)",
     "formula": "scale(((correlation(adv20, low, 5) + ((high + low) / 2)) - close))",
     "pre": ["adv20 = TS_MEAN(val, 20)  # средний оборот"],
     "ret": "SCALE(TS_CORR(adv20, lo, 5) + (h + lo) / 2 - c)",
     "gloss": "масштабированное отклонение середины диапазона от close"},
    {"num": 29, "fields": "c", "data": "close (returns)",
     "formula": "(min(product(rank(rank(scale(log(sum(ts_min(rank(rank((-1 * rank(delta((close - 1), 5))))), 2), 1))))), 1), 5) + ts_rank(delay((-1 * returns), 6), 5))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "base = RANK(RANK(-1.0 * RANK(DELTA(c - 1.0, 5))))  # вложенные ранги 5-дн. изменения (close-1)",
             "tmin = TS_MIN(base, 2)  # 2-дн. временной минимум рангов",
             "scaled = RANK(RANK(SCALE(LOG(tmin))))  # log->scale->rank->rank (sum/·1 и product/·1 = тождество)",
             "left = TS_MIN(scaled, 5)  # min(...,5): 5-дн. временной минимум"],
     "ret": "left + TS_RANK(SHIFT(-1.0 * r, 6), 5)",
     "gloss": "вложенный реверсал плюс ts_rank задержанной обратной доходности"},
    {"num": 30, "fields": "c v", "data": "close, volume",
     "formula": "(((1.0 - rank(((sign((close - delay(close, 1))) + sign((delay(close, 1) - delay(close, 2)))) + sign((delay(close, 2) - delay(close, 3)))))) * sum(volume, 5)) / sum(volume, 20))",
     "pre": ["s = SIGN(c - SHIFT(c, 1)) + SIGN(SHIFT(c, 1) - SHIFT(c, 2)) + SIGN(SHIFT(c, 2) - SHIFT(c, 3))  # сумма знаков 3 дней"],
     "ret": "((1.0 - RANK(s)) * TS_SUM(v, 5)) / TS_SUM(v, 20)",
     "gloss": "обратный трёхдневный momentum, взвешенный относительным объёмом"},
    {"num": 31, "fields": "c lo val", "data": "close, low, value (adv20)",
     "formula": "((rank(rank(rank(decay_linear((-1 * rank(rank(delta(close, 10)))), 10)))) + rank((-1 * delta(close, 3)))) + sign(scale(correlation(adv20, low, 12))))",
     "pre": ["adv20 = TS_MEAN(val, 20)  # средний оборот",
             "p1 = RANK(RANK(RANK(DECAYLINEAR(-1.0 * RANK(RANK(DELTA(c, 10))), 10))))  # сглаженный 10-дн. реверсал",
             "p2 = RANK(-1.0 * DELTA(c, 3))  # короткий реверсал",
             "p3 = SIGN(SCALE(TS_CORR(adv20, lo, 12)))  # знак связи оборота и low"],
     "ret": "p1 + p2 + p3",
     "gloss": "сумма сглаженного реверсала, короткого реверсала и знака корреляции"},
    {"num": 32, "fields": "c vw", "data": "close, vwap",
     "formula": "(scale(((sum(close, 7) / 7) - close)) + (20 * scale(correlation(vwap, delay(close, 5), 230))))",
     "pre": [], "ret": "SCALE(TS_SUM(c, 7) / 7 - c) + 20.0 * SCALE(TS_CORR(vw, SHIFT(c, 5), 230))",
     "gloss": "реверсал к недельному среднему плюс долгая связь vwap с лагом close"},
    {"num": 33, "fields": "o c", "data": "open, close",
     "formula": "rank((-1 * ((1 - (open / close))^1)))",
     "pre": [], "ret": "RANK(-1.0 * ((1.0 - o / c) ** 1))",
     "gloss": "ранг обратного гэпа открытие/закрытие"},
    {"num": 34, "fields": "c", "data": "close (returns)",
     "formula": "rank(((1 - rank((stddev(returns, 2) / stddev(returns, 5)))) + (1 - rank(delta(close, 1)))))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "ratio = TS_STD(r, 2) / TS_STD(r, 5).replace(0.0, np.nan)  # коротко/долгая волатильность"],
     "ret": "RANK((1.0 - RANK(ratio)) + (1.0 - RANK(DELTA(c, 1))))",
     "gloss": "ранг сочетания стабильности волатильности и реверсала"},
    {"num": 35, "fields": "c h lo v", "data": "close, high, low, volume (returns)",
     "formula": "((Ts_Rank(volume, 32) * (1 - Ts_Rank(((close + high) - low), 16))) * (1 - Ts_Rank(returns, 32)))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)"],
     "ret": "(TS_RANK(v, 32) * (1.0 - TS_RANK((c + h) - lo, 16))) * (1.0 - TS_RANK(r, 32))",
     "gloss": "всплеск объёма при низком ценовом уровне и доходности"},
    {"num": 36, "fields": "o c v vw val", "data": "open, close, volume, vwap, value (adv20)",
     "formula": "(((((2.21 * rank(correlation((close - open), delay(volume, 1), 15))) + (0.7 * rank((open - close)))) + (0.73 * rank(Ts_Rank(delay((-1 * returns), 6), 5)))) + rank(abs(correlation(vwap, adv20, 6)))) + (0.6 * rank((((sum(close, 200) / 200) - open) * (close - open)))))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "adv20 = TS_MEAN(val, 20)  # средний оборот",
             "t1 = 2.21 * RANK(TS_CORR(c - o, SHIFT(v, 1), 15))",
             "t2 = 0.7 * RANK(o - c)",
             "t3 = 0.73 * RANK(TS_RANK(SHIFT(-1.0 * r, 6), 5))",
             "t4 = RANK(np.abs(TS_CORR(vw, adv20, 6)))",
             "t5 = 0.6 * RANK((TS_SUM(c, 200) / 200 - o) * (c - o))"],
     "ret": "t1 + t2 + t3 + t4 + t5",
     "gloss": "многофакторная взвешенная сумма (импульс/реверсал/объём)"},
    {"num": 37, "fields": "o c", "data": "open, close",
     "formula": "(rank(correlation(delay((open - close), 1), close, 200)) + rank((open - close)))",
     "pre": [], "ret": "RANK(TS_CORR(SHIFT(o - c, 1), c, 200)) + RANK(o - c)",
     "gloss": "долгая корреляция лаг(open-close) с close плюс ранг гэпа"},
    {"num": 38, "fields": "o c", "data": "open, close",
     "formula": "((-1 * rank(Ts_Rank(close, 10))) * rank((close / open)))",
     "pre": [], "ret": "(-1.0 * RANK(TS_RANK(c, 10))) * RANK(c / o)",
     "gloss": "минус позиция close за 10 дней × ранг внутридневного роста"},
    {"num": 39, "fields": "c v val", "data": "close, volume, value (adv20)",
     "formula": "((-1 * rank((delta(close, 7) * (1 - rank(decay_linear((volume / adv20), 9)))))) * (1 + rank(sum(returns, 250))))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "adv20 = TS_MEAN(val, 20)  # средний оборот",
             "p1 = -1.0 * RANK(DELTA(c, 7) * (1.0 - RANK(DECAYLINEAR(v / adv20, 9))))",
             "p2 = 1.0 + RANK(TS_SUM(r, 250))"],
     "ret": "p1 * p2",
     "gloss": "реверсал 7-дн. импульса с поправкой на объём и годовую доходность"},
    {"num": 40, "fields": "h v", "data": "high, volume",
     "formula": "((-1 * rank(stddev(high, 10))) * correlation(high, volume, 10))",
     "pre": [], "ret": "(-1.0 * RANK(TS_STD(h, 10))) * TS_CORR(h, v, 10)",
     "gloss": "минус ранг волатильности high × корреляция high/volume"},
    {"num": 41, "fields": "h lo vw", "data": "high, low, vwap",
     "formula": "(((high * low)^0.5) - vwap)",
     "pre": [], "ret": "(h * lo) ** 0.5 - vw",
     "gloss": "отклонение геометрической средней диапазона от vwap"},
    {"num": 42, "fields": "c vw", "data": "close, vwap",
     "formula": "(rank((vwap - close)) / rank((vwap + close)))",
     "pre": [], "ret": "RANK(vw - c) / RANK(vw + c)",
     "gloss": "контрарианская позиция vwap-close, взвешенная уровнем цены"},
    {"num": 43, "fields": "c v val", "data": "close, volume, value (adv20)",
     "formula": "(ts_rank((volume / adv20), 20) * ts_rank((-1 * delta(close, 7)), 8))",
     "pre": ["adv20 = TS_MEAN(val, 20)  # средний оборот"],
     "ret": "TS_RANK(v / adv20, 20) * TS_RANK(-1.0 * DELTA(c, 7), 8)",
     "gloss": "всплеск относительного объёма × реверсал 7-дн. импульса"},
    {"num": 44, "fields": "h v", "data": "high, volume",
     "formula": "(-1 * correlation(high, rank(volume), 5))",
     "pre": [], "ret": "-1.0 * TS_CORR(h, RANK(v), 5)",
     "gloss": "минус 5-дн. корреляция high и ранга объёма"},
    {"num": 45, "fields": "c v", "data": "close, volume",
     "formula": "(-1 * ((rank((sum(delay(close, 5), 20) / 20)) * correlation(close, volume, 2)) * rank(correlation(sum(close, 5), sum(close, 20), 2))))",
     "pre": ["p1 = RANK(TS_SUM(SHIFT(c, 5), 20) / 20)  # ранг среднего лаг-close",
             "cv2 = c.rolling(2, min_periods=2).corr(v, pairwise=False)  # 2-дн. корр. close/volume (окно<5)",
             "s5 = TS_SUM(c, 5)",
             "s20 = TS_SUM(c, 20)",
             "ccorr2 = s5.rolling(2, min_periods=2).corr(s20, pairwise=False)  # 2-дн. корр. сумм (окно<5)"],
     "ret": "-1.0 * (p1 * cv2 * RANK(ccorr2))",
     "gloss": "связь уровня цены, корреляций цена/объём и краткосрочных сумм"},
    {"num": 46, "fields": "c", "data": "close",
     "formula": "((0.25 < (((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) - close) / 10))) ? (-1 * 1) : (((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) - close) / 10)) < 0) ? 1 : ((-1 * 1) * (close - delay(close, 1)))))",
     "pre": ["metric = (SHIFT(c, 20) - SHIFT(c, 10)) / 10 - (SHIFT(c, 10) - c) / 10  # кривизна 20/10-дн. тренда",
             "inner = _ite(metric < 0, 1.0, -1.0 * (c - SHIFT(c, 1)))"],
     "ret": "_ite(0.25 < metric, -1.0, inner)",
     "gloss": "сигнал по кривизне 20/10-дн. тренда"},
    {"num": 47, "fields": "c h v vw val", "data": "close, high, volume, vwap, value (adv20)",
     "formula": "((((rank((1 / close)) * volume) / adv20) * ((high * rank((high - close))) / (sum(high, 5) / 5))) - rank((vwap - delay(vwap, 5))))",
     "pre": ["adv20 = TS_MEAN(val, 20)  # средний оборот",
             "part = ((RANK(1.0 / c) * v) / adv20) * ((h * RANK(h - c)) / (TS_SUM(h, 5) / 5))"],
     "ret": "part - RANK(vw - SHIFT(vw, 5))",
     "gloss": "дешевизна+объём и позиция к high минус ранг 5-дн. изменения vwap"},
    {"num": 49, "fields": "c", "data": "close",
     "formula": "(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) - close) / 10)) < (-1 * 0.1)) ? 1 : ((-1 * 1) * (close - delay(close, 1))))",
     "pre": ["metric = (SHIFT(c, 20) - SHIFT(c, 10)) / 10 - (SHIFT(c, 10) - c) / 10  # кривизна тренда"],
     "ret": "_ite(metric < -0.1, 1.0, -1.0 * (c - SHIFT(c, 1)))",
     "gloss": "тренд-следование при сильной отрицательной кривизне, иначе реверсал"},
    {"num": 50, "fields": "v vw", "data": "volume, vwap",
     "formula": "(-1 * ts_max(rank(correlation(rank(volume), rank(vwap), 5)), 5))",
     "pre": [], "ret": "-1.0 * TS_MAX(RANK(TS_CORR(RANK(v), RANK(vw), 5)), 5)",
     "gloss": "минус 5-дн. максимум ранга корреляции объёма и vwap"},
    {"num": 51, "fields": "c", "data": "close",
     "formula": "(((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) - close) / 10)) < (-1 * 0.05)) ? 1 : ((-1 * 1) * (close - delay(close, 1))))",
     "pre": ["metric = (SHIFT(c, 20) - SHIFT(c, 10)) / 10 - (SHIFT(c, 10) - c) / 10  # кривизна тренда"],
     "ret": "_ite(metric < -0.05, 1.0, -1.0 * (c - SHIFT(c, 1)))",
     "gloss": "как #49, порог -0.05"},
    {"num": 52, "fields": "c lo v", "data": "close, low, volume (returns)",
     "formula": "((((-1 * ts_min(low, 5)) + delay(ts_min(low, 5), 5)) * rank(((sum(returns, 240) - sum(returns, 20)) / 220))) * ts_rank(volume, 5))",
     "pre": ["r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)",
             "tmin = TS_MIN(lo, 5)  # 5-дн. минимум low",
             "p1 = (-1.0 * tmin) + SHIFT(tmin, 5)",
             "p2 = RANK((TS_SUM(r, 240) - TS_SUM(r, 20)) / 220)"],
     "ret": "p1 * p2 * TS_RANK(v, 5)",
     "gloss": "сдвиг 5-дн. минимума × среднесрочная доходность × всплеск объёма"},
    {"num": 53, "fields": "c h lo", "data": "close, high, low",
     "formula": "(-1 * delta((((close - low) - (high - close)) / (close - low)), 9))",
     "pre": ["x = ((c - lo) - (h - c)) / (c - lo).replace(0.0, np.nan)  # позиция close в диапазоне (защита от 0)"],
     "ret": "-1.0 * DELTA(x, 9)",
     "gloss": "минус 9-дн. изменение позиции close в дневном диапазоне"},
    {"num": 54, "fields": "o c h lo", "data": "open, close, high, low",
     "formula": "((-1 * ((low - close) * (open^5))) / ((low - high) * (close^5)))",
     "pre": ["num = -1.0 * ((lo - c) * (o ** 5))",
             "den = (lo - h) * (c ** 5)"],
     "ret": "num / den.replace(0.0, np.nan)",
     "gloss": "степенное отношение положения close/open в диапазоне"},
    {"num": 55, "fields": "c h lo v", "data": "close, high, low, volume",
     "formula": "(-1 * correlation(rank(((close - ts_min(low, 12)) / (ts_max(high, 12) - ts_min(low, 12)))), rank(volume), 6))",
     "pre": ["rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)  # 12-дн. диапазон (защита от 0)",
             "pos = (c - TS_MIN(lo, 12)) / rng"],
     "ret": "-1.0 * TS_CORR(RANK(pos), RANK(v), 6)",
     "gloss": "минус корреляция позиции в 12-дн. канале и ранга объёма"},
    {"num": 57, "fields": "c vw", "data": "close, vwap",
     "formula": "(0 - (1 * ((close - vwap) / decay_linear(rank(ts_argmax(close, 30)), 2))))",
     "pre": ["dl = DECAYLINEAR(RANK(TS_ARGMAX(c, 30)), 2).replace(0.0, np.nan)  # свежесть 30-дн. максимума (защита от 0)"],
     "ret": "0.0 - ((c - vw) / dl)",
     "gloss": "минус отклонение close от vwap, нормированное свежестью максимума"},
    {"num": 60, "fields": "c h lo v", "data": "close, high, low, volume",
     "formula": "(0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high - low)) * volume)))) - scale(rank(ts_argmax(close, 10))))))",
     "pre": ["rng = (h - lo).replace(0.0, np.nan)  # дневной диапазон (защита от 0)",
             "x = (((c - lo) - (h - c)) / rng) * v",
             "part = 2.0 * SCALE(RANK(x)) - SCALE(RANK(TS_ARGMAX(c, 10)))"],
     "ret": "0.0 - part",
     "gloss": "минус баланс денежного потока против свежести 10-дн. максимума"},
    {"num": 61, "fields": "vw val", "data": "vwap, value (adv180)",
     "formula": "(rank((vwap - ts_min(vwap, 16.1219))) < rank(correlation(vwap, adv180, 17.9282)))",
     "pre": ["adv180 = TS_MEAN(val, 180)",
             "lhs = RANK(vw - TS_MIN(vw, 16))  # окно floor(16.12)=16",
             "rhs = RANK(TS_CORR(vw, adv180, 17))  # окно floor(17.93)=17"],
     "ret": "(lhs < rhs).astype(float)",
     "gloss": "булев: рост vwap над минимумом против связи vwap с оборотом"},
    {"num": 62, "fields": "o h lo vw val", "data": "open, high, low, vwap, value (adv20)",
     "formula": "((rank(correlation(vwap, sum(adv20, 22.4101), 9.91009)) < rank(((rank(open) + rank(open)) < (rank(((high + low) / 2)) + rank(high))))) * -1)",
     "pre": ["adv20 = TS_MEAN(val, 20)",
             "inner = ((RANK(o) + RANK(o)) < (RANK((h + lo) / 2) + RANK(h))).astype(float)",
             "lhs = RANK(TS_CORR(vw, TS_SUM(adv20, 22), 9))  # окна floor(22.41)=22, floor(9.91)=9"],
     "ret": "(lhs < RANK(inner)).astype(float) * -1.0",
     "gloss": "минус булев по корреляции vwap/adv и структуре открытия"},
    {"num": 64, "fields": "o h lo vw val", "data": "open, high, low, vwap, value (adv120)",
     "formula": "((rank(correlation(sum(((open * 0.178404) + (low * (1 - 0.178404))), 12.7054), sum(adv120, 12.7054), 16.6208)) < rank(delta(((((high + low) / 2) * 0.178404) + (vwap * (1 - 0.178404))), 3.69741))) * -1)",
     "pre": ["adv120 = TS_MEAN(val, 120)",
             "mix1 = o * 0.178404 + lo * (1 - 0.178404)",
             "lhs = RANK(TS_CORR(TS_SUM(mix1, 12), TS_SUM(adv120, 12), 16))  # окна floor",
             "mix2 = ((h + lo) / 2) * 0.178404 + vw * (1 - 0.178404)",
             "rhs = RANK(DELTA(mix2, 3))  # floor(3.697)=3"],
     "ret": "(lhs < rhs).astype(float) * -1.0",
     "gloss": "минус булев по корреляции смеси цен с оборотом"},
    {"num": 65, "fields": "o vw val", "data": "open, vwap, value (adv60)",
     "formula": "((rank(correlation(((open * 0.00817205) + (vwap * (1 - 0.00817205))), sum(adv60, 8.6911), 6.40374)) < rank((open - ts_min(open, 13.635)))) * -1)",
     "pre": ["adv60 = TS_MEAN(val, 60)",
             "mix = o * 0.00817205 + vw * (1 - 0.00817205)",
             "lhs = RANK(TS_CORR(mix, TS_SUM(adv60, 8), 6))",
             "rhs = RANK(o - TS_MIN(o, 13))  # floor(13.635)=13"],
     "ret": "(lhs < rhs).astype(float) * -1.0",
     "gloss": "минус булев: смесь open/vwap vs позиция open к минимуму"},
    {"num": 66, "fields": "o h lo vw", "data": "open, high, low, vwap",
     "formula": "((rank(decay_linear(delta(vwap, 3.51013), 7.23052)) + Ts_Rank(decay_linear(((((low * 0.96633) + (low * (1 - 0.96633))) - vwap) / (open - ((high + low) / 2))), 11.4157), 6.72611)) * -1)",
     "pre": ["p1 = RANK(DECAYLINEAR(DELTA(vw, 3), 7))  # floor(3.51)=3, floor(7.23)=7",
             "den = (o - (h + lo) / 2).replace(0.0, np.nan)  # защита от 0",
             "inner = (lo - vw) / den  # (low*0.966+low*0.034)=low",
             "p2 = TS_RANK(DECAYLINEAR(inner, 11), 6)  # floor(11.42)=11, floor(6.73)=6"],
     "ret": "(p1 + p2) * -1.0",
     "gloss": "минус сумма сглаженного изменения vwap и позиции low к середине диапазона"},
    {"num": 68, "fields": "c h lo val", "data": "close, high, low, value (adv15)",
     "formula": "((Ts_Rank(correlation(rank(high), rank(adv15), 8.91644), 13.9333) < rank(delta(((close * 0.518371) + (low * (1 - 0.518371))), 1.06157))) * -1)",
     "pre": ["adv15 = TS_MEAN(val, 15)",
             "lhs = TS_RANK(TS_CORR(RANK(h), RANK(adv15), 8), 13)  # floor(8.92)=8, floor(13.93)=13",
             "mix = c * 0.518371 + lo * (1 - 0.518371)",
             "rhs = RANK(DELTA(mix, 1))  # floor(1.06)=1"],
     "ret": "(lhs < rhs).astype(float) * -1.0",
     "gloss": "минус булев: корреляция high/adv vs изменение смеси close/low"},
    {"num": 71, "fields": "o c lo vw val", "data": "open, close, low, vwap, value (adv180)",
     "formula": "max(Ts_Rank(decay_linear(correlation(Ts_Rank(close, 3.43976), Ts_Rank(adv180, 12.0647), 18.0175), 4.20501), 15.6948), Ts_Rank(decay_linear((rank(((low + open) - (vwap + vwap)))^2), 16.4662), 4.4388))",
     "pre": ["adv180 = TS_MEAN(val, 180)",
             "a = TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 3), TS_RANK(adv180, 12), 18), 4), 15)",
             "b = TS_RANK(DECAYLINEAR(RANK((lo + o) - (vw + vw)) ** 2, 16), 4)"],
     "ret": "GREATER(a, b)",
     "gloss": "максимум сглаженных сигналов (корреляция close/adv и позиция low+open)"},
    {"num": 72, "fields": "h lo v vw val", "data": "high, low, volume, vwap, value (adv40)",
     "formula": "(rank(decay_linear(correlation(((high + low) / 2), adv40, 8.93345), 10.1519)) / rank(decay_linear(correlation(Ts_Rank(vwap, 3.72469), Ts_Rank(volume, 18.5188), 6.86671), 2.95011)))",
     "pre": ["adv40 = TS_MEAN(val, 40)",
             "num = RANK(DECAYLINEAR(TS_CORR((h + lo) / 2, adv40, 8), 10))",
             "den = RANK(DECAYLINEAR(TS_CORR(TS_RANK(vw, 3), TS_RANK(v, 18), 6), 2))"],
     "ret": "num / den",
     "gloss": "отношение сглаженных корреляций середины диапазона и vwap с объёмом"},
    {"num": 73, "fields": "o lo vw", "data": "open, low, vwap",
     "formula": "(max(rank(decay_linear(delta(vwap, 4.72775), 2.91864)), Ts_Rank(decay_linear(((delta(((open * 0.147155) + (low * (1 - 0.147155))), 2.03608) / ((open * 0.147155) + (low * (1 - 0.147155)))) * -1), 3.33829), 16.7411)) * -1)",
     "pre": ["mix = o * 0.147155 + lo * (1 - 0.147155)",
             "a = RANK(DECAYLINEAR(DELTA(vw, 4), 2))  # floor(4.73)=4, floor(2.92)=2",
             "inner = (DELTA(mix, 2) / mix) * -1.0  # floor(2.04)=2",
             "b = TS_RANK(DECAYLINEAR(inner, 3), 16)  # floor(3.34)=3, floor(16.74)=16"],
     "ret": "GREATER(a, b) * -1.0",
     "gloss": "минус максимум сглаженного изменения vwap и относительного изменения смеси"},
    {"num": 74, "fields": "c h v vw val", "data": "close, high, volume, vwap, value (adv30)",
     "formula": "((rank(correlation(close, sum(adv30, 37.4843), 15.1365)) < rank(correlation(rank(((high * 0.0261661) + (vwap * (1 - 0.0261661)))), rank(volume), 11.4791))) * -1)",
     "pre": ["adv30 = TS_MEAN(val, 30)",
             "lhs = RANK(TS_CORR(c, TS_SUM(adv30, 37), 15))",
             "mix = h * 0.0261661 + vw * (1 - 0.0261661)",
             "rhs = RANK(TS_CORR(RANK(mix), RANK(v), 11))"],
     "ret": "(lhs < rhs).astype(float) * -1.0",
     "gloss": "минус булев: корреляция close/adv vs смеси high/vwap с объёмом"},
    {"num": 75, "fields": "lo v vw val", "data": "low, volume, vwap, value (adv50)",
     "formula": "(rank(correlation(vwap, volume, 4.24304)) < rank(correlation(rank(low), rank(adv50), 12.4413)))",
     "pre": ["adv50 = TS_MEAN(val, 50)",
             "corr4 = vw.rolling(4, min_periods=4).corr(v, pairwise=False)  # 4-дн. корр. (окно<5, инлайн)",
             "lhs = RANK(corr4)",
             "rhs = RANK(TS_CORR(RANK(lo), RANK(adv50), 12))"],
     "ret": "(lhs < rhs).astype(float)",
     "gloss": "булев: корреляция vwap/volume против связи low с оборотом"},
    {"num": 77, "fields": "h lo vw val", "data": "high, low, vwap, value (adv40)",
     "formula": "min(rank(decay_linear(((((high + low) / 2) + high) - (vwap + high)), 20.0451)), rank(decay_linear(correlation(((high + low) / 2), adv40, 3.1614), 5.64125)))",
     "pre": ["adv40 = TS_MEAN(val, 40)",
             "a = RANK(DECAYLINEAR(((h + lo) / 2 + h) - (vw + h), 20))",
             "mid = (h + lo) / 2",
             "corr3 = mid.rolling(3, min_periods=3).corr(adv40, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)",
             "b = RANK(DECAYLINEAR(corr3, 5))"],
     "ret": "LESS(a, b)",
     "gloss": "минимум сглаженной позиции середины диапазона и корреляции с оборотом"},
    {"num": 78, "fields": "lo v vw val", "data": "low, volume, vwap, value (adv40)",
     "formula": "(rank(correlation(sum(((low * 0.352233) + (vwap * (1 - 0.352233))), 19.7428), sum(adv40, 19.7428), 6.83313))^rank(correlation(rank(vwap), rank(volume), 5.77492)))",
     "pre": ["adv40 = TS_MEAN(val, 40)",
             "mix = lo * 0.352233 + vw * (1 - 0.352233)",
             "base = RANK(TS_CORR(TS_SUM(mix, 19), TS_SUM(adv40, 19), 6))",
             "expo = RANK(TS_CORR(RANK(vw), RANK(v), 5))"],
     "ret": "base ** expo",
     "gloss": "степенная комбинация корреляций смеси low/vwap и vwap/volume"},
    {"num": 81, "fields": "v vw val", "data": "volume, vwap, value (adv10)",
     "formula": "((rank(Log(product(rank((rank(correlation(vwap, sum(adv10, 49.6054), 8.47743))^4)), 14.9655))) < rank(correlation(rank(vwap), rank(volume), 5.07914))) * -1)",
     "pre": ["adv10 = TS_MEAN(val, 10)",
             "inner = RANK(TS_CORR(vw, TS_SUM(adv10, 49), 8)) ** 4",
             "lhs = RANK(LOG(PRODUCT(RANK(inner), 14)))  # floor(14.97)=14",
             "rhs = RANK(TS_CORR(RANK(vw), RANK(v), 5))"],
     "ret": "(lhs < rhs).astype(float) * -1.0",
     "gloss": "минус булев по логарифму произведения рангов корреляции"},
    {"num": 83, "fields": "c h lo v vw", "data": "close, high, low, volume, vwap",
     "formula": "((rank(delay(((high - low) / (sum(close, 5) / 5)), 2)) * rank(rank(volume))) / (((high - low) / (sum(close, 5) / 5)) / (vwap - close)))",
     "pre": ["hl = (h - lo) / (TS_SUM(c, 5) / 5)  # относительный диапазон",
             "num = RANK(SHIFT(hl, 2)) * RANK(RANK(v))",
             "den = hl / (vw - c).replace(0.0, np.nan)  # защита от 0"],
     "ret": "num / den",
     "gloss": "относительный диапазон и объём против внутридневного спреда"},
    {"num": 84, "fields": "c vw", "data": "close, vwap",
     "formula": "SignedPower(Ts_Rank((vwap - ts_max(vwap, 15.3217)), 20.7127), delta(close, 4.96796))",
     "pre": ["base = TS_RANK(vw - TS_MAX(vw, 15), 20)  # floor(15.32)=15, floor(20.71)=20",
             "expo = DELTA(c, 4)  # floor(4.97)=4"],
     "ret": "SIGNEDPOWER(base, expo)",
     "gloss": "знак-степень позиции vwap с показателем из 4-дн. изменения close"},
    {"num": 85, "fields": "c h lo v val", "data": "close, high, low, volume, value (adv30)",
     "formula": "(rank(correlation(((high * 0.876703) + (close * (1 - 0.876703))), adv30, 9.61331))^rank(correlation(Ts_Rank(((high + low) / 2), 3.70596), Ts_Rank(volume, 10.1595), 7.11408)))",
     "pre": ["adv30 = TS_MEAN(val, 30)",
             "mix = h * 0.876703 + c * (1 - 0.876703)",
             "base = RANK(TS_CORR(mix, adv30, 9))",
             "expo = RANK(TS_CORR(TS_RANK((h + lo) / 2, 3), TS_RANK(v, 10), 7))"],
     "ret": "base ** expo",
     "gloss": "степенная комбинация корреляций смеси high/close с оборотом"},
    {"num": 86, "fields": "o c vw val", "data": "open, close, vwap, value (adv20)",
     "formula": "((Ts_Rank(correlation(close, sum(adv20, 14.7444), 6.00049), 20.4195) < rank(((open + close) - (vwap + open)))) * -1)",
     "pre": ["adv20 = TS_MEAN(val, 20)",
             "lhs = TS_RANK(TS_CORR(c, TS_SUM(adv20, 14), 6), 20)  # окна floor",
             "rhs = RANK((o + c) - (vw + o))"],
     "ret": "(lhs < rhs).astype(float) * -1.0",
     "gloss": "минус булев: корреляция close/adv vs (close-vwap)"},
    {"num": 88, "fields": "o c h lo val", "data": "open, close, high, low, value (adv60)",
     "formula": "min(rank(decay_linear(((rank(open) + rank(low)) - (rank(high) + rank(close))), 8.06882)), Ts_Rank(decay_linear(correlation(Ts_Rank(close, 8.44728), Ts_Rank(adv60, 20.6966), 8.01266), 6.65053), 2.61957))",
     "pre": ["adv60 = TS_MEAN(val, 60)",
             "a = RANK(DECAYLINEAR((RANK(o) + RANK(lo)) - (RANK(h) + RANK(c)), 8))",
             "b = TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 8), TS_RANK(adv60, 20), 8), 6), 2)"],
     "ret": "LESS(a, b)",
     "gloss": "минимум сглаженной структуры OHLC-рангов и корреляции close/adv"},
    {"num": 92, "fields": "o c h lo val", "data": "open, close, high, low, value (adv30)",
     "formula": "min(Ts_Rank(decay_linear(((((high + low) / 2) + close) < (low + open)), 14.7221), 18.8683), Ts_Rank(decay_linear(correlation(rank(low), rank(adv30), 7.58555), 6.94024), 6.80584))",
     "pre": ["adv30 = TS_MEAN(val, 30)",
             "cond = (((h + lo) / 2 + c) < (lo + o)).astype(float)",
             "a = TS_RANK(DECAYLINEAR(cond, 14), 18)",
             "b = TS_RANK(DECAYLINEAR(TS_CORR(RANK(lo), RANK(adv30), 7), 6), 6)"],
     "ret": "LESS(a, b)",
     "gloss": "минимум сглаженного ценового условия и корреляции low/adv"},
    {"num": 94, "fields": "vw val", "data": "vwap, value (adv60)",
     "formula": "((rank((vwap - ts_min(vwap, 11.5783)))^Ts_Rank(correlation(Ts_Rank(vwap, 19.6462), Ts_Rank(adv60, 4.02992), 18.0926), 2.70756)) * -1)",
     "pre": ["adv60 = TS_MEAN(val, 60)",
             "base = RANK(vw - TS_MIN(vw, 11))  # floor(11.58)=11",
             "expo = TS_RANK(TS_CORR(TS_RANK(vw, 19), TS_RANK(adv60, 4), 18), 2)"],
     "ret": "(base ** expo) * -1.0",
     "gloss": "минус степенная позиция vwap над минимумом с корреляционным показателем"},
    {"num": 95, "fields": "o h lo val", "data": "open, high, low, value (adv40)",
     "formula": "(rank((open - ts_min(open, 12.4105))) < Ts_Rank((rank(correlation(sum(((high + low) / 2), 19.1351), sum(adv40, 19.1351), 12.8742))^5), 11.7584))",
     "pre": ["adv40 = TS_MEAN(val, 40)",
             "lhs = RANK(o - TS_MIN(o, 12))  # floor(12.41)=12",
             "inner = RANK(TS_CORR(TS_SUM((h + lo) / 2, 19), TS_SUM(adv40, 19), 12)) ** 5",
             "rhs = TS_RANK(inner, 11)  # floor(11.76)=11"],
     "ret": "(lhs < rhs).astype(float)",
     "gloss": "булев: позиция open к минимуму против корреляции середины диапазона"},
    {"num": 96, "fields": "c v vw val", "data": "close, volume, vwap, value (adv60)",
     "formula": "(max(Ts_Rank(decay_linear(correlation(rank(vwap), rank(volume), 3.83878), 4.16783), 8.38151), Ts_Rank(decay_linear(Ts_ArgMax(correlation(Ts_Rank(close, 7.45404), Ts_Rank(adv60, 4.13242), 3.65459), 12.6556), 14.0365), 13.4143)) * -1)",
     "pre": ["adv60 = TS_MEAN(val, 60)",
             "rvw = RANK(vw)",
             "rv = RANK(v)",
             "corrA = rvw.rolling(3, min_periods=3).corr(rv, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)",
             "a = TS_RANK(DECAYLINEAR(corrA, 4), 8)",
             "tc = TS_RANK(c, 7)",
             "ta = TS_RANK(adv60, 4)",
             "corrB = tc.rolling(3, min_periods=3).corr(ta, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)",
             "b = TS_RANK(DECAYLINEAR(TS_ARGMAX(corrB, 12), 14), 13)"],
     "ret": "GREATER(a, b) * -1.0",
     "gloss": "минус максимум сглаженных корреляций vwap/volume и close/adv"},
    {"num": 98, "fields": "o vw val", "data": "open, vwap, value (adv5, adv15)",
     "formula": "(rank(decay_linear(correlation(vwap, sum(adv5, 26.4719), 4.58418), 7.18088)) - rank(decay_linear(Ts_Rank(Ts_ArgMin(correlation(rank(open), rank(adv15), 20.8187), 8.62571), 6.95668), 8.07206)))",
     "pre": ["adv5 = TS_MEAN(val, 5)",
             "adv15 = TS_MEAN(val, 15)",
             "corr4 = vw.rolling(4, min_periods=4).corr(TS_SUM(adv5, 26), pairwise=False)  # 4-дн. корр. (окно<5, инлайн)",
             "p1 = RANK(DECAYLINEAR(corr4, 7))",
             "inner = TS_RANK(TS_ARGMIN(TS_CORR(RANK(o), RANK(adv15), 20), 8), 6)",
             "p2 = RANK(DECAYLINEAR(inner, 8))"],
     "ret": "p1 - p2",
     "gloss": "разность сглаженных корреляций vwap/adv и позиции open/adv"},
    {"num": 99, "fields": "h lo v val", "data": "high, low, volume, value (adv60)",
     "formula": "((rank(correlation(sum(((high + low) / 2), 19.8975), sum(adv60, 19.8975), 8.8136)) < rank(correlation(low, volume, 6.28259))) * -1)",
     "pre": ["adv60 = TS_MEAN(val, 60)",
             "lhs = RANK(TS_CORR(TS_SUM((h + lo) / 2, 19), TS_SUM(adv60, 19), 8))",
             "rhs = RANK(TS_CORR(lo, v, 6))"],
     "ret": "(lhs < rhs).astype(float) * -1.0",
     "gloss": "минус булев: корреляция середины диапазона/adv vs low/volume"},
    {"num": 101, "fields": "o c h lo", "data": "open, close, high, low",
     "formula": "((close - open) / ((high - low) + .001))",
     "pre": [], "ret": "(c - o) / ((h - lo) + 0.001)",
     "gloss": "внутридневное давление close-open к диапазону"},
]

# 19 inapplicable-missing-field stubs: 18 industry-neutralised + 1 market-cap. Each is a valid
# seed whose entrypoint returns an all-NaN wide frame; the harness classifies it as inapplicable,
# NOT an execution error. The docstring names the missing field and cites the formula number.
_IND = "industry classification"
_IND_RU = "отраслевая классификация (industry/sector/subindustry)"
_CAP = "market cap"
_CAP_RU = "рыночная капитализация (cap)"
STUBS: list[dict] = [
    {"num": 48, "field": _IND, "field_ru": _IND_RU,
     "formula": "(indneutralize(((correlation(delta(close, 1), delta(delay(close, 1), 1), 250) * delta(close, 1)) / close), IndClass.subindustry) / sum(((delta(close, 1) / delay(close, 1))^2), 250))"},
    {"num": 56, "field": _CAP, "field_ru": _CAP_RU,
     "formula": "(0 - (1 * (rank((sum(returns, 10) / sum(sum(returns, 2), 3))) * rank((returns * cap)))))"},
    {"num": 58, "field": _IND, "field_ru": _IND_RU,
     "formula": "(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.sector), volume, 3.92795), 7.89291), 5.50322))"},
    {"num": 59, "field": _IND, "field_ru": _IND_RU,
     "formula": "(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(((vwap * 0.728317) + (vwap * (1 - 0.728317))), IndClass.industry), volume, 4.25197), 16.2289), 8.19648))"},
    {"num": 63, "field": _IND, "field_ru": _IND_RU,
     "formula": "((rank(decay_linear(delta(IndNeutralize(close, IndClass.industry), 2.25164), 8.22237)) - rank(decay_linear(correlation(((vwap * 0.318108) + (open * (1 - 0.318108))), sum(adv180, 37.2467), 13.557), 12.2883))) * -1)"},
    {"num": 67, "field": _IND, "field_ru": _IND_RU,
     "formula": "((rank((high - ts_min(high, 2.14593)))^rank(correlation(IndNeutralize(vwap, IndClass.sector), IndNeutralize(adv20, IndClass.subindustry), 6.02936))) * -1)"},
    {"num": 69, "field": _IND, "field_ru": _IND_RU,
     "formula": "((rank(ts_max(delta(IndNeutralize(vwap, IndClass.industry), 2.72412), 4.79344))^Ts_Rank(correlation(((close * 0.490655) + (vwap * (1 - 0.490655))), adv20, 4.92416), 9.0615)) * -1)"},
    {"num": 70, "field": _IND, "field_ru": _IND_RU,
     "formula": "((rank(delta(vwap, 1.29456))^Ts_Rank(correlation(IndNeutralize(close, IndClass.industry), adv50, 17.8256), 17.9171)) * -1)"},
    {"num": 76, "field": _IND, "field_ru": _IND_RU,
     "formula": "(max(rank(decay_linear(delta(vwap, 1.24383), 11.8259)), Ts_Rank(decay_linear(Ts_Rank(correlation(IndNeutralize(low, IndClass.sector), adv81, 8.14941), 19.569), 17.1543), 19.383)) * -1)"},
    {"num": 79, "field": _IND, "field_ru": _IND_RU,
     "formula": "(rank(delta(IndNeutralize(((close * 0.60733) + (open * (1 - 0.60733))), IndClass.sector), 1.23438)) < rank(correlation(Ts_Rank(vwap, 3.60973), Ts_Rank(adv150, 9.18637), 14.6644)))"},
    {"num": 80, "field": _IND, "field_ru": _IND_RU,
     "formula": "((rank(Sign(delta(IndNeutralize(((open * 0.868128) + (high * (1 - 0.868128))), IndClass.industry), 4.04545)))^Ts_Rank(correlation(high, adv10, 5.11456), 5.53756)) * -1)"},
    {"num": 82, "field": _IND, "field_ru": _IND_RU,
     "formula": "(min(rank(decay_linear(delta(open, 1.46063), 14.8717)), Ts_Rank(decay_linear(correlation(IndNeutralize(volume, IndClass.sector), ((open * 0.634196) + (open * (1 - 0.634196))), 17.4842), 6.92131), 13.4283)) * -1)"},
    {"num": 87, "field": _IND, "field_ru": _IND_RU,
     "formula": "(max(rank(decay_linear(delta(((close * 0.369701) + (vwap * (1 - 0.369701))), 1.91233), 2.65461)), Ts_Rank(decay_linear(abs(correlation(IndNeutralize(adv81, IndClass.industry), close, 13.4132)), 4.89768), 14.4535)) * -1)"},
    {"num": 89, "field": _IND, "field_ru": _IND_RU,
     "formula": "(Ts_Rank(decay_linear(correlation(((low * 0.967285) + (low * (1 - 0.967285))), adv10, 6.94279), 5.51607), 3.79744) - Ts_Rank(decay_linear(delta(IndNeutralize(vwap, IndClass.industry), 3.48158), 10.1466), 15.3012))"},
    {"num": 90, "field": _IND, "field_ru": _IND_RU,
     "formula": "((rank((close - ts_max(close, 4.66719)))^Ts_Rank(correlation(IndNeutralize(adv40, IndClass.subindustry), low, 5.38375), 3.21856)) * -1)"},
    {"num": 91, "field": _IND, "field_ru": _IND_RU,
     "formula": "((Ts_Rank(decay_linear(decay_linear(correlation(IndNeutralize(close, IndClass.industry), volume, 9.74928), 16.398), 3.83219), 4.8667) - rank(decay_linear(correlation(vwap, adv30, 4.01303), 2.6809))) * -1)"},
    {"num": 93, "field": _IND, "field_ru": _IND_RU,
     "formula": "(Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.industry), adv81, 17.4193), 19.848), 7.54455) / rank(decay_linear(delta(((close * 0.524434) + (vwap * (1 - 0.524434))), 2.77377), 16.2664)))"},
    {"num": 97, "field": _IND, "field_ru": _IND_RU,
     "formula": "((rank(decay_linear(delta(IndNeutralize(((low * 0.721001) + (vwap * (1 - 0.721001))), IndClass.industry), 3.3705), 20.4523)) - Ts_Rank(decay_linear(Ts_Rank(correlation(Ts_Rank(low, 7.87871), Ts_Rank(adv60, 17.255), 4.97547), 18.5925), 15.7152), 6.71659)) * -1)"},
    {"num": 100, "field": _IND, "field_ru": _IND_RU,
     "formula": "(0 - (1 * (((1.5 * scale(indneutralize(indneutralize(rank(((((close - low) - (high - close)) / (high - low)) * volume)), IndClass.subindustry), IndClass.subindustry))) - scale(indneutralize((correlation(close, rank(adv20), 5) - rank(ts_argmin(close, 30))), IndClass.subindustry))) * (volume / adv20))))"},
]


def _sanitise_doc(text: str) -> str:
    """Defensively break any call-token adjacency the IGNORECASE guard would reject in prose.

    The paper formulas never place `open`/`file`/`input`/`eval`/`exec` immediately before `(`,
    so this is a no-op in practice; it protects against future edits that would (e.g. the
    "the open (auction) price" hazard from RESEARCH Pitfall 4).
    """
    return re.sub(r"(?i)\b(open|file|input|eval|exec|raw_input)(\s*)\(", r"\1\2· (", text)


def _needed(body_text: str) -> tuple[list[str], list[str], bool, bool]:
    """Derive (helper imports, ops imports, needs numpy, needs _ite) from the body source."""
    helpers = [op for op in HELPER_OPS if re.search(rf"\b{op}\b", body_text)]
    ops = [op for op in OPS_OPS if re.search(rf"\b{op}\b", body_text)]
    need_ite = "_ite(" in body_text
    need_np = "np." in body_text or need_ite
    return helpers, ops, need_np, need_ite


def _docstring(num: int, formula: str, data: str) -> str:
    note = ""
    if "returns" in formula:
        note += " returns = close.pct_change()."
    if "adv" in formula:
        note += " adv{d} = TS_MEAN(value, d)."
    body = (
        f"Alpha#{num} (Kakushadze 2016): {formula}.\n\n"
        f"Data: {data}.\n"
        f"Source: arXiv:1601.00991 Appendix A.{note}\n"
    )
    return _sanitise_doc(body)


def _render(rec: dict) -> str:
    """Render one computable formula record to a full seed-file source string."""
    body_lines = [f"{FIELDS[k][0]}  # {FIELDS[k][1]}" for k in rec["fields"].split()]
    body_lines += rec["pre"]
    body_lines.append(f"return {rec['ret']}  # {rec['gloss']}")
    body_text = "\n".join(body_lines)
    helpers, ops, need_np, need_ite = _needed(body_text)

    out = ['"""' + _docstring(rec["num"], rec["formula"], rec["data"]) + '"""']
    out.append("from __future__ import annotations")
    out.append("")
    if need_np:
        out.append("import numpy as np")
    out.append("import pandas as pd")
    out.append("")
    if helpers:
        out.append("from helper import " + ", ".join(helpers))
    if ops:
        out.append("from seed_pools.ops import " + ", ".join(ops))
    out.append("")
    out.append("")
    if need_ite:
        out.append(_ITE_SRC)
        out.append("")
        out.append("")
    out.append("def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:")
    for line in body_lines:
        out.append("    " + line)
    return "\n".join(out) + "\n"


def _render_stub(rec: dict) -> str:
    """Render one inapplicable-missing-field stub: valid seed, all-NaN wide frame, named field."""
    field, field_ru = rec["field"], rec["field_ru"]
    out = [
        '"""' + _sanitise_doc(
            f"Alpha#{rec['num']} (Kakushadze 2016): inapplicable-missing-field ({field}).\n\n"
            f"Formula: {rec['formula']}.\n"
            f"Data: none — this formula needs {field}, absent from the MOEX panel; the harness "
            f"records it as inapplicable-missing-field, not an execution error.\n"
            f"Source: arXiv:1601.00991 Appendix A.\n"
        ) + '"""',
        "from __future__ import annotations",
        "",
        "import pandas as pd",
        "",
        "",
        "def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:",
        f"    # Требуется {field_ru}, которого нет в панели MOEX — возвращаем all-NaN wide-фрейм.",
        '    return panel["close"].unstack("secid") * float("nan")',
    ]
    return "\n".join(out) + "\n"


def _assert_clean(name: str, text: str) -> None:
    """Fail generation if a rendered seed would trip the production static gate (IGNORECASE)."""
    hits = [p for p in _DANGEROUS_PATTERNS if re.search(p, text, re.IGNORECASE)]
    if hits:
        raise SystemExit(f"{name} trips static gate: {hits}")


def generate_all() -> list[str]:
    """Render every formula + stub into src/seed_pools/alpha101/; return sorted basenames."""
    POOL_DIR.mkdir(parents=True, exist_ok=True)
    names: list[str] = []
    for rec in FORMULAS:
        name = f"seed_a101_{rec['num']:03d}.py"
        text = _render(rec)
        _assert_clean(name, text)
        (POOL_DIR / name).write_text(text)
        names.append(name)
    for rec in STUBS:
        name = f"seed_a101_{rec['num']:03d}.py"
        text = _render_stub(rec)
        _assert_clean(name, text)
        (POOL_DIR / name).write_text(text)
        names.append(name)
    # Manifest for subset selection; flag the inapplicable formula numbers in the index schema.
    from seed_pools.manifest import write_manifest

    index = write_manifest("alpha101", names)
    data = json.loads(index.read_text())
    data["inapplicable"] = sorted(rec["num"] for rec in STUBS)
    index.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return sorted(names)


def run_smoke(n: int) -> None:
    """Regenerate, then run n computable seeds (must be causal) + all stubs (must not throw).

    Mirrors scripts/smoke_eval.py: loads the real TRAIN panel and calls the Stage-2 leakcheck
    (static scan + prefix replay). Computable seeds must be causal; stubs return all-NaN and
    only need to execute. Run: PYTHONPATH=src .venv/bin/python scripts/gen_alpha101.py --smoke N.
    """
    import sys

    sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # bare `from helper import ...`
    sys.path.insert(0, str(ROOT / "src"))                     # seed_pools.ops, foundation
    from factor_research.leakcheck import check_factor_code
    from foundation.panel_loader import load_panel

    panel = load_panel("train", include_warmup=True)
    print(f"smoke panel {panel.shape}, names {panel.index.get_level_values('secid').nunique()}")
    comp = [rec["num"] for rec in FORMULAS]
    # Exercise the tricky paths first: ternary, inline (<5) correlation, signedpower,
    # greater/less, boolean comparators, division guards.
    priority = [1, 7, 9, 21, 29, 46, 15, 45, 75, 77, 96, 98, 54, 84, 71, 88, 101, 60, 62, 81]
    ordered = [x for x in priority if x in comp] + [x for x in comp if x not in priority]
    sample = ordered[: min(n, len(ordered))]
    failures: list[tuple[str, str]] = []
    for num in sample:
        path = POOL_DIR / f"seed_a101_{num:03d}.py"
        res = check_factor_code(path.read_text(), panel)
        print(f"  seed_a101_{num:03d}  causal={'ok' if res['ok'] else 'FAIL'}")
        if not res["ok"]:
            why = (res["static_findings"][0]["reason"] if res["static_findings"]
                   else f"replay {res['replay']['n_mismatch']}+{res['replay']['n_nan_mismatch']} "
                        f"(err={res['replay']['error']})")
            failures.append((f"seed_a101_{num:03d}", why))
    for num in sorted(rec["num"] for rec in STUBS):
        path = POOL_DIR / f"seed_a101_{num:03d}.py"
        res = check_factor_code(path.read_text(), panel)
        err = res["replay"].get("error")
        if err:
            failures.append((f"seed_a101_{num:03d}(stub)", err))
    print(f"smoke: {len(sample)} computable causal, {len(STUBS)} stubs executed")
    if failures:
        print("\nSMOKE FAILURES:")
        for name, why in failures:
            print(f"  {name}: {why}")
        raise SystemExit(1)
    print("smoke OK")


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate the Alpha101 seed pool.")
    ap.add_argument("--smoke", type=int, default=0, metavar="N",
                    help="after generating, run N computable seeds + all stubs through the leakcheck")
    args = ap.parse_args()
    names = generate_all()
    print(f"generated {len(names)} Alpha101 seed files in {POOL_DIR}")
    if args.smoke:
        run_smoke(args.smoke)


if __name__ == "__main__":
    main()
