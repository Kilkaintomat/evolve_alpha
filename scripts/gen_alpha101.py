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
     "pre": ["r = c.pct_change()  # доходность close-to-close",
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
     "pre": ["r = c.pct_change()  # доходность",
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
     "pre": ["r = c.pct_change()  # доходность"],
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
     "pre": ["r = c.pct_change()  # доходность",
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
     "pre": ["r = c.pct_change()  # доходность",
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
     "pre": ["r = c.pct_change()  # доходность",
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
     "pre": ["r = c.pct_change()  # доходность",
             "ratio = TS_STD(r, 2) / TS_STD(r, 5).replace(0.0, np.nan)  # коротко/долгая волатильность"],
     "ret": "RANK((1.0 - RANK(ratio)) + (1.0 - RANK(DELTA(c, 1))))",
     "gloss": "ранг сочетания стабильности волатильности и реверсала"},
    {"num": 35, "fields": "c h lo v", "data": "close, high, low, volume (returns)",
     "formula": "((Ts_Rank(volume, 32) * (1 - Ts_Rank(((close + high) - low), 16))) * (1 - Ts_Rank(returns, 32)))",
     "pre": ["r = c.pct_change()  # доходность"],
     "ret": "(TS_RANK(v, 32) * (1.0 - TS_RANK((c + h) - lo, 16))) * (1.0 - TS_RANK(r, 32))",
     "gloss": "всплеск объёма при низком ценовом уровне и доходности"},
    {"num": 36, "fields": "o c v vw val", "data": "open, close, volume, vwap, value (adv20)",
     "formula": "(((((2.21 * rank(correlation((close - open), delay(volume, 1), 15))) + (0.7 * rank((open - close)))) + (0.73 * rank(Ts_Rank(delay((-1 * returns), 6), 5)))) + rank(abs(correlation(vwap, adv20, 6)))) + (0.6 * rank((((sum(close, 200) / 200) - open) * (close - open)))))",
     "pre": ["r = c.pct_change()  # доходность",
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
     "pre": ["r = c.pct_change()  # доходность",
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
]

# 19 inapplicable stubs are populated in Task 3.
STUBS: list[dict] = []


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
    return sorted(names)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate the Alpha101 seed pool.")
    ap.parse_args()
    names = generate_all()
    print(f"generated {len(names)} Alpha101 seed files in {POOL_DIR}")


if __name__ == "__main__":
    main()
