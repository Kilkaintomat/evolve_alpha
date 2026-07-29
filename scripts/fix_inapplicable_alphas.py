"""Reimplement the 19 previously-inapplicable Alpha101 seeds with real MOEX data.

Each of these was an all-NaN stub because its WorldQuant formula needs a field absent from
the base panel. We now supply those fields from the MOEX ISS API (see build_panel/fetch_*):
  - IndNeutralize(x, IndClass.*)  ->  INDNEUTRALIZE(x, panel["sector"].unstack("secid")),
    demean within the per-bar MOEX sector-index membership (FROM-gated); whole-market
    fallback where a name has no sector on a bar.
  - cap (Alpha#56)               ->  panel column ``cap`` = close * as-of shares outstanding.
  - adv{d}                       ->  TS_MEAN(value, d), the established codebase convention.
Fractional windows are floored (peer convention, e.g. seed_a101_073). Formulas are the
audited docstrings (arXiv:1601.00991 Appendix A); only the missing-field handling changed.

Run:
    PYTHONPATH=src gigaevo_env/bin/python scripts/fix_inapplicable_alphas.py
"""
from __future__ import annotations

import ast
from pathlib import Path

POOL = Path(__file__).resolve().parent.parent / "src" / "seed_pools" / "alpha101"

# (num, formula, data, ind, adv, cap, helpers, ops, body)
FACTORS = [
    (48,
     "(indneutralize(((correlation(delta(close, 1), delta(delay(close, 1), 1), 250) * delta(close, 1)) / close), IndClass.subindustry) / sum(((delta(close, 1) / delay(close, 1))^2), 250))",
     "close", True, False, False,
     "DELTA, SHIFT, TS_CORR, TS_SUM", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    dc1 = DELTA(c, 1)
    corr = TS_CORR(dc1, DELTA(SHIFT(c, 1), 1), 250)
    num = INDNEUTRALIZE((corr * dc1) / c, sec)
    den = TS_SUM((dc1 / SHIFT(c, 1)) ** 2, 250)
    return num / den'''),

    (56,
     "(0 - (1 * (rank((sum(returns, 10) / sum(sum(returns, 2), 3))) * rank((returns * cap)))))",
     "close, cap", False, False, True,
     "RANK, TS_SUM", "",
     '''    c = panel["close"].unstack("secid")
    cap = panel["cap"].unstack("secid")
    r = c.pct_change(fill_method=None)
    t1 = RANK(TS_SUM(r, 10) / TS_SUM(TS_SUM(r, 2), 3))
    t2 = RANK(r * cap)
    return -1.0 * (t1 * t2)'''),

    (58,
     "(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.sector), volume, 3.92795), 7.89291), 5.50322))",
     "volume, vwap", True, False, False,
     "TS_CORR, DECAYLINEAR, TS_RANK", "INDNEUTRALIZE",
     '''    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    corr = TS_CORR(INDNEUTRALIZE(vw, sec), v, 5)  # floor(3.93)=3 -> 5 (TS_CORR min obs)
    return -1.0 * TS_RANK(DECAYLINEAR(corr, 7), 5)'''),

    (59,
     "(-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(((vwap * 0.728317) + (vwap * (1 - 0.728317))), IndClass.industry), volume, 4.25197), 16.2289), 8.19648))",
     "volume, vwap", True, False, False,
     "TS_CORR, DECAYLINEAR, TS_RANK", "INDNEUTRALIZE",
     '''    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = vw * 0.728317 + vw * (1 - 0.728317)
    corr = TS_CORR(INDNEUTRALIZE(mix, sec), v, 5)  # floor(4.25)=4 -> 5 (TS_CORR min obs)
    return -1.0 * TS_RANK(DECAYLINEAR(corr, 16), 8)'''),

    (63,
     "((rank(decay_linear(delta(IndNeutralize(close, IndClass.industry), 2.25164), 8.22237)) - rank(decay_linear(correlation(((vwap * 0.318108) + (open * (1 - 0.318108))), sum(adv180, 37.2467), 13.557), 12.2883))) * -1)",
     "close, open, vwap, value", True, True, False,
     "RANK, DECAYLINEAR, DELTA, TS_CORR, TS_SUM, TS_MEAN", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(c, sec), 2), 8))
    mix = vw * 0.318108 + o * (1 - 0.318108)
    corr = TS_CORR(mix, TS_SUM(TS_MEAN(val, 180), 37), 13)
    t2 = RANK(DECAYLINEAR(corr, 12))
    return (t1 - t2) * -1.0'''),

    (67,
     "((rank((high - ts_min(high, 2.14593)))^rank(correlation(IndNeutralize(vwap, IndClass.sector), IndNeutralize(adv20, IndClass.subindustry), 6.02936))) * -1)",
     "high, vwap, value", True, True, False,
     "RANK, TS_MIN, TS_CORR, TS_MEAN", "INDNEUTRALIZE",
     '''    h = panel["high"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    adv20 = TS_MEAN(val, 20)
    t1 = RANK(h - TS_MIN(h, 2))
    corr = TS_CORR(INDNEUTRALIZE(vw, sec), INDNEUTRALIZE(adv20, sec), 6)
    return (t1 ** RANK(corr)) * -1.0'''),

    (69,
     "((rank(ts_max(delta(IndNeutralize(vwap, IndClass.industry), 2.72412), 4.79344))^Ts_Rank(correlation(((close * 0.490655) + (vwap * (1 - 0.490655))), adv20, 4.92416), 9.0615)) * -1)",
     "close, vwap, value", True, True, False,
     "RANK, TS_MAX, DELTA, TS_RANK, TS_CORR, TS_MEAN", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(TS_MAX(DELTA(INDNEUTRALIZE(vw, sec), 2), 4))
    mix = c * 0.490655 + vw * (1 - 0.490655)
    t2 = TS_RANK(TS_CORR(mix, TS_MEAN(val, 20), 5), 9)  # corr floor(4.92)=4 -> 5
    return (t1 ** t2) * -1.0'''),

    (70,
     "((rank(delta(vwap, 1.29456))^Ts_Rank(correlation(IndNeutralize(close, IndClass.industry), adv50, 17.8256), 17.9171)) * -1)",
     "close, vwap, value", True, True, False,
     "RANK, DELTA, TS_RANK, TS_CORR, TS_MEAN", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(DELTA(vw, 1))
    t2 = TS_RANK(TS_CORR(INDNEUTRALIZE(c, sec), TS_MEAN(val, 50), 17), 17)
    return (t1 ** t2) * -1.0'''),

    (76,
     "(max(rank(decay_linear(delta(vwap, 1.24383), 11.8259)), Ts_Rank(decay_linear(Ts_Rank(correlation(IndNeutralize(low, IndClass.sector), adv81, 8.14941), 19.569), 17.1543), 19.383)) * -1)",
     "low, vwap, value", True, True, False,
     "RANK, DECAYLINEAR, DELTA, TS_CORR, TS_MEAN, TS_RANK", "INDNEUTRALIZE, GREATER",
     '''    lo = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(DECAYLINEAR(DELTA(vw, 1), 11))
    corr = TS_CORR(INDNEUTRALIZE(lo, sec), TS_MEAN(val, 81), 8)
    t2 = TS_RANK(DECAYLINEAR(TS_RANK(corr, 19), 17), 19)
    return GREATER(t1, t2) * -1.0'''),

    (79,
     "(rank(delta(IndNeutralize(((close * 0.60733) + (open * (1 - 0.60733))), IndClass.sector), 1.23438)) < rank(correlation(Ts_Rank(vwap, 3.60973), Ts_Rank(adv150, 9.18637), 14.6644)))",
     "close, open, vwap, value", True, True, False,
     "RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = c * 0.60733 + o * (1 - 0.60733)
    t1 = RANK(DELTA(INDNEUTRALIZE(mix, sec), 1))
    t2 = RANK(TS_CORR(TS_RANK(vw, 3), TS_RANK(TS_MEAN(val, 150), 9), 14))
    out = (t1 < t2).astype(float)
    return out.where(t1.notna() & t2.notna())'''),

    (80,
     "((rank(Sign(delta(IndNeutralize(((open * 0.868128) + (high * (1 - 0.868128))), IndClass.industry), 4.04545)))^Ts_Rank(correlation(high, adv10, 5.11456), 5.53756)) * -1)",
     "open, high, value", True, True, False,
     "RANK, SIGN, DELTA, TS_RANK, TS_CORR, TS_MEAN", "INDNEUTRALIZE",
     '''    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = o * 0.868128 + h * (1 - 0.868128)
    t1 = RANK(SIGN(DELTA(INDNEUTRALIZE(mix, sec), 4)))
    t2 = TS_RANK(TS_CORR(h, TS_MEAN(val, 10), 5), 5)
    return (t1 ** t2) * -1.0'''),

    (82,
     "(min(rank(decay_linear(delta(open, 1.46063), 14.8717)), Ts_Rank(decay_linear(correlation(IndNeutralize(volume, IndClass.sector), ((open * 0.634196) + (open * (1 - 0.634196))), 17.4842), 6.92131), 13.4283)) * -1)",
     "open, volume", True, False, False,
     "RANK, DECAYLINEAR, DELTA, TS_CORR, TS_RANK", "INDNEUTRALIZE, LESS",
     '''    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(DECAYLINEAR(DELTA(o, 1), 14))
    mix = o * 0.634196 + o * (1 - 0.634196)
    corr = TS_CORR(INDNEUTRALIZE(v, sec), mix, 17)
    t2 = TS_RANK(DECAYLINEAR(corr, 6), 13)
    return LESS(t1, t2) * -1.0'''),

    (87,
     "(max(rank(decay_linear(delta(((close * 0.369701) + (vwap * (1 - 0.369701))), 1.91233), 2.65461)), Ts_Rank(decay_linear(abs(correlation(IndNeutralize(adv81, IndClass.industry), close, 13.4132)), 4.89768), 14.4535)) * -1)",
     "close, vwap, value", True, True, False,
     "RANK, DECAYLINEAR, DELTA, TS_CORR, TS_MEAN, TS_RANK", "INDNEUTRALIZE, GREATER",
     '''    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = c * 0.369701 + vw * (1 - 0.369701)
    t1 = RANK(DECAYLINEAR(DELTA(mix, 1), 2))
    corr = TS_CORR(INDNEUTRALIZE(TS_MEAN(val, 81), sec), c, 13)
    t2 = TS_RANK(DECAYLINEAR(corr.abs(), 4), 14)
    return GREATER(t1, t2) * -1.0'''),

    (89,
     "(Ts_Rank(decay_linear(correlation(((low * 0.967285) + (low * (1 - 0.967285))), adv10, 6.94279), 5.51607), 3.79744) - Ts_Rank(decay_linear(delta(IndNeutralize(vwap, IndClass.industry), 3.48158), 10.1466), 15.3012))",
     "low, vwap, value", True, True, False,
     "TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, DELTA", "INDNEUTRALIZE",
     '''    lo = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = lo * 0.967285 + lo * (1 - 0.967285)
    t1 = TS_RANK(DECAYLINEAR(TS_CORR(mix, TS_MEAN(val, 10), 6), 5), 3)
    t2 = TS_RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(vw, sec), 3), 10), 15)
    return t1 - t2'''),

    (90,
     "((rank((close - ts_max(close, 4.66719)))^Ts_Rank(correlation(IndNeutralize(adv40, IndClass.subindustry), low, 5.38375), 3.21856)) * -1)",
     "close, low, value", True, True, False,
     "RANK, TS_MAX, TS_RANK, TS_CORR, TS_MEAN", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    lo = panel["low"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(c - TS_MAX(c, 4))
    t2 = TS_RANK(TS_CORR(INDNEUTRALIZE(TS_MEAN(val, 40), sec), lo, 5), 3)
    return (t1 ** t2) * -1.0'''),

    (91,
     "((Ts_Rank(decay_linear(decay_linear(correlation(IndNeutralize(close, IndClass.industry), volume, 9.74928), 16.398), 3.83219), 4.8667) - rank(decay_linear(correlation(vwap, adv30, 4.01303), 2.6809))) * -1)",
     "close, volume, vwap, value", True, True, False,
     "TS_CORR, TS_RANK, DECAYLINEAR, RANK, TS_MEAN", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    corr = TS_CORR(INDNEUTRALIZE(c, sec), v, 9)
    t1 = TS_RANK(DECAYLINEAR(DECAYLINEAR(corr, 16), 3), 4)
    t2 = RANK(DECAYLINEAR(TS_CORR(vw, TS_MEAN(val, 30), 5), 2))  # corr floor(4.01)=4 -> 5
    return (t1 - t2) * -1.0'''),

    (93,
     "(Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.industry), adv81, 17.4193), 19.848), 7.54455) / rank(decay_linear(delta(((close * 0.524434) + (vwap * (1 - 0.524434))), 2.77377), 16.2664)))",
     "close, vwap, value", True, True, False,
     "TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, RANK, DELTA", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = TS_RANK(DECAYLINEAR(TS_CORR(INDNEUTRALIZE(vw, sec), TS_MEAN(val, 81), 17), 19), 7)
    mix = c * 0.524434 + vw * (1 - 0.524434)
    t2 = RANK(DECAYLINEAR(DELTA(mix, 2), 16))
    return t1 / t2'''),

    (97,
     "((rank(decay_linear(delta(IndNeutralize(((low * 0.721001) + (vwap * (1 - 0.721001))), IndClass.industry), 3.3705), 20.4523)) - Ts_Rank(decay_linear(Ts_Rank(correlation(Ts_Rank(low, 7.87871), Ts_Rank(adv60, 17.255), 4.97547), 18.5925), 15.7152), 6.71659)) * -1)",
     "low, vwap, value", True, True, False,
     "RANK, DECAYLINEAR, DELTA, TS_CORR, TS_RANK, TS_MEAN", "INDNEUTRALIZE",
     '''    lo = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = lo * 0.721001 + vw * (1 - 0.721001)
    t1 = RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(mix, sec), 3), 20))
    corr = TS_CORR(TS_RANK(lo, 7), TS_RANK(TS_MEAN(val, 60), 17), 5)  # corr floor(4.98)=4 -> 5
    t2 = TS_RANK(DECAYLINEAR(TS_RANK(corr, 18), 15), 6)
    return (t1 - t2) * -1.0'''),

    (100,
     "(0 - (1 * (((1.5 * scale(indneutralize(indneutralize(rank(((((close - low) - (high - close)) / (high - low)) * volume)), IndClass.subindustry), IndClass.subindustry))) - scale(indneutralize((correlation(close, rank(adv20), 5) - rank(ts_argmin(close, 30))), IndClass.subindustry))) * (volume / adv20))))",
     "close, high, low, volume, value", True, True, False,
     "SCALE, TS_MEAN, TS_CORR, RANK, TS_ARGMIN", "INDNEUTRALIZE",
     '''    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mfv = (((c - lo) - (h - c)) / (h - lo)) * v
    term1 = 1.5 * SCALE(INDNEUTRALIZE(INDNEUTRALIZE(RANK(mfv), sec), sec))
    adv20 = TS_MEAN(val, 20)
    inner = TS_CORR(c, RANK(adv20), 5) - RANK(30 - TS_ARGMIN(c, 30))  # WorldQuant ts_argmin = индекс минимума от старшего бара
    term2 = SCALE(INDNEUTRALIZE(inner, sec))
    return -1.0 * ((term1 - term2) * (v / adv20))'''),
]


def _note(ind: bool, adv: bool, cap: bool) -> str:
    parts = []
    if ind:
        parts.append("IndNeutralize by per-bar MOEX sector (panel column 'sector', "
                      "FROM-gated via scripts/fetch_sector.py); whole-market fallback where "
                      "a name has no sector on a bar.")
    if adv:
        parts.append("adv{d}=TS_MEAN(value, d).")
    if cap:
        parts.append("cap = close * as-of shares outstanding (panel column 'cap').")
    return (" " + " ".join(parts)) if parts else ""


def _file_text(num, formula, data, ind, adv, cap, helpers, ops, body) -> str:
    imports = f"from helper import {helpers}\n"
    if ops:
        imports += f"from seed_pools.ops import {ops}\n"
    return (
        f'"""Alpha#{num} (Kakushadze 2016): {formula}.\n\n'
        f'Data: {data}.{_note(ind, adv, cap)}\n'
        f'Source: arXiv:1601.00991 Appendix A.\n'
        f'"""\n'
        'from __future__ import annotations\n\n'
        'import pandas as pd\n\n'
        f'{imports}\n\n'
        'def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:\n'
        f'{body}\n'
    )


def main() -> None:
    for num, formula, data, ind, adv, cap, helpers, ops, body in FACTORS:
        text = _file_text(num, formula, data, ind, adv, cap, helpers, ops, body)
        ast.parse(text)  # fail loudly on any transcription typo
        path = POOL / f"seed_a101_{num:03d}.py"
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path.name}  (ind={ind} adv={adv} cap={cap})")
    print(f"\n{len(FACTORS)} factors rewritten in {POOL}")


if __name__ == "__main__":
    main()
