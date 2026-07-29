# Alpha191 (GTJA / Guotai Junan) — Formula Inventory (grounded translation)

**Pool:** alpha191 (SEED-03)  ·  **Formulas:** 191  ·  **Emitted:** 2026-07-17

This is OUR DSL transcription of every GTJA Alpha191 formula, and the single source of truth
`scripts/gen_alpha191.py` parses to render the seed pool `src/seed_pools/alpha191/`. The GTJA
reference implementation (github.com/wpwpwpwpwpwpwpwpwp/Alpha-101-GTJA-191, `GTJA_Alpha191.py`)
was read online **only** to translate the mathematics of each formula; it is unlicensed and
targets pandas<0.18, so **no reference code is copied, vendored, or committed**. `SMA(X,N,M)`
and `WMA(X,N)` are translated from the Guotai Junan report definitions (true recursion
`Y_t=(m*X_t+(n-m)*Y_(t-1))/n` and 0.9^i weights), NOT the reference's `ewma` approximation.

## Variable map (predeclared per seed, from the `fields` column)

| token | panel source | note |
|-------|--------------|------|
| `c`  | `close.unstack("secid")`  | close |
| `o`  | `open.unstack("secid")`   | open |
| `h`  | `high.unstack("secid")`   | day high |
| `l`  | `low.unstack("secid")`    | day low |
| `v`  | `volume.unstack("secid")` | volume (shares) |
| `vw` | `vwap.unstack("secid")`   | GTJA avg_price / VWAP |
| `val`| `value.unstack("secid")`  | GTJA AMOUNT (rubles) — NOT `turnover` (a ratio) |
| `ret`| `c.pct_change(fill_method=None)` | daily close-to-close return; пропуск бара остаётся NaN, а не нулём |
| `pc` | `c.shift(1)`              | GTJA prev_close |
| `bm` | `imoex.groupby(level="begin").first()` | benchmark index LEVEL (CSI300 substitute); one per date. Only for formulas where the index enters as a day feature (#75, #181, #182) |
| `bmret` | `bm.pct_change(fill_method=None)` | benchmark index RETURN; the regressor of the market model (#30, #149) |

Operators come from `helper` (RANK, DELTA, SHIFT, TS_*, DECAYLINEAR, REGBETA, CORR, TS_CORR,
SIGN, LOG, EMA) and `seed_pools.ops` (SMA_CN, WMA_CN, COUNT, SUMIF, HIGHDAY, LOWDAY, REGRESI,
COVARIANCE, PRODUCT, GREATER, LESS, SLOPE_T). GTJA MAX(a,b)/MIN(a,b) map to elementwise
GREATER/LESS; TSMAX/TSMIN map to TS_MAX/TS_MIN; DELAY→SHIFT; CORR→TS_CORR (elementwise per
name). The benchmark index has **no open** in the MOEX panel, so #182 (and #75) approximate the
index up/down day from `bm` vs `SHIFT(bm,1)` — flagged `benchmark-adapt`.

## Disposition classes

- `computable` — expressible from OHLCV + vwap + amount + prev_close on the MOEX panel.
- `benchmark-adapt` — depends on the market index; realised on IMOEX (`bm`); see the note.
- `inapplicable-missing-field` — needs a field the panel lacks; named with the missing field.

## Inventory

| # | expression | fields | class | confidence | provenance |
| --- | --- | --- | --- | --- | --- |
| 1 | -1 * TS_CORR(RANK(DELTA(LOG(v), 1)), RANK((c - o) / o), 6) | v c o | computable | high | translated from GTJA report formula 1 |
| 2 | -1 * DELTA(((c - l) - (h - c)) / (h - l), 1) | c l h | computable | high | translated from GTJA report formula 2 |
| 3 | TS_SUM((c - LESS(l, pc).where(c > pc, GREATER(h, pc))).where(c != pc, 0.0), 6) | c l h pc | computable | medium | translated from GTJA report formula 3 |
| 4 | ((v / TS_MEAN(v, 20) >= 1.0).astype(float) * 2 - 1).where(TS_MEAN(c, 2) >= TS_MEAN(c, 8) - TS_STD(c, 8), 1.0).where(TS_MEAN(c, 8) + TS_STD(c, 8) >= TS_MEAN(c, 2), -1.0) | c v | computable | low | translated from GTJA report formula 4 |
| 5 | -1 * TS_MAX(TS_CORR(TS_RANK(v, 5), TS_RANK(h, 5), 5), 3) | v h | computable | high | translated from GTJA report formula 5 |
| 6 | -1 * RANK(SIGN(DELTA(o * 0.85 + h * 0.15, 4))) | o h | computable | high | translated from GTJA report formula 6 |
| 7 | (RANK(TS_MAX(vw - c, 3)) + RANK(TS_MIN(vw - c, 3))) * RANK(DELTA(v, 3)) | vw c v | computable | medium | translated from GTJA report formula 7 — MAX(x,3)/MIN(x,3) here are TSMAX/TSMIN over a 3-bar window, not the elementwise maximum with the constant 3 (audit 2026-07-23). |
| 8 | RANK(-1 * DELTA((h + l) / 2 * 0.2 + vw * 0.8, 4)) | h l vw | computable | high | translated from GTJA report formula 8 |
| 9 | SMA_CN(((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / v, 7, 2) | h l v | computable | high | translated from GTJA report formula 9 |
| 10 | RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5)) | c ret | computable | medium | translated from GTJA report formula 10 |
| 11 | TS_SUM(((c - l) - (h - c)) / (h - l) * v, 6) | c l h v | computable | high | translated from GTJA report formula 11 |
| 12 | RANK(o - TS_SUM(vw, 10) / 10) * (-1 * RANK(np.abs(c - vw))) | o vw c | computable | high | translated from GTJA report formula 12 |
| 13 | (h * l) ** 0.5 - vw | h l vw | computable | high | translated from GTJA report formula 13 |
| 14 | c - SHIFT(c, 5) | c | computable | high | translated from GTJA report formula 14 |
| 15 | o / pc - 1 | o pc | computable | high | translated from GTJA report formula 15 |
| 16 | -1 * TS_MAX(RANK(TS_CORR(RANK(v), RANK(vw), 5)), 5) | v vw | computable | high | translated from GTJA report formula 16 |
| 17 | RANK(vw - TS_MAX(vw, 15)) ** DELTA(c, 5) | vw c | computable | medium | translated from GTJA report formula 17 |
| 18 | c / SHIFT(c, 5) | c | computable | high | translated from GTJA report formula 18 |
| 19 | (((c - SHIFT(c, 5)) / c).where(c != SHIFT(c, 5), 0.0)).where(c >= SHIFT(c, 5), (c - SHIFT(c, 5)) / SHIFT(c, 5)) | c | computable | medium | translated from GTJA report formula 19 |
| 20 | (c - SHIFT(c, 6)) / SHIFT(c, 6) * 100 | c | computable | high | translated from GTJA report formula 20 |
| 21 | SLOPE_T(TS_MEAN(c, 6), 6) | c | computable | high | translated from GTJA report formula 21 |
| 22 | SMA_CN((c - TS_MEAN(c, 6)) / TS_MEAN(c, 6) - SHIFT((c - TS_MEAN(c, 6)) / TS_MEAN(c, 6), 3), 12, 1) | c | computable | high | translated from GTJA report formula 22 |
| 23 | SMA_CN(TS_STD(c, 20).where(c > pc, 0.0), 20, 1) / (SMA_CN(TS_STD(c, 20).where(c > pc, 0.0), 20, 1) + SMA_CN(TS_STD(c, 20).where(c <= pc, 0.0), 20, 1)) * 100 | c pc | computable | high | translated from GTJA report formula 23 |
| 24 | SMA_CN(c - SHIFT(c, 5), 5, 1) | c | computable | high | translated from GTJA report formula 24 |
| 25 | -1 * RANK(DELTA(c, 7) * (1 - RANK(DECAYLINEAR(v / TS_MEAN(v, 20), 9)))) * (1 + RANK(TS_SUM(ret, 250))) | c v ret | computable | high | translated from GTJA report formula 25 |
| 26 | TS_SUM(c, 7) / 7 - c + TS_CORR(vw, SHIFT(c, 5), 230) | c vw | computable | high | translated from GTJA report formula 26 |
| 27 | WMA_CN((c - SHIFT(c, 3)) / SHIFT(c, 3) * 100 + (c - SHIFT(c, 6)) / SHIFT(c, 6) * 100, 12) | c | computable | high | translated from GTJA report formula 27 |
| 28 | 3 * SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1) - 2 * SMA_CN(SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1), 3, 1) | c l h | computable | high | translated from GTJA report formula 28 |
| 29 | (c - SHIFT(c, 6)) / SHIFT(c, 6) * v | c v | computable | high | translated from GTJA report formula 29 |
| 30 | WMA_CN((ret - REGBETA(ret, bmret, 60).mul(bmret, axis=0)) ** 2, 20) | ret bmret | benchmark-adapt | low | translated from GTJA report formula 30 — GTJA #30 regresses stock return on the Fama-French MKT/SMB/HML factors; MOEX has no SMB/HML, so we approximate with a single-factor market-model residual on the IMOEX RETURN (bmret, not the index level). |
| 31 | (c - TS_MEAN(c, 12)) / TS_MEAN(c, 12) * 100 | c | computable | high | translated from GTJA report formula 31 |
| 32 | -1 * TS_SUM(RANK(RANK(h).rolling(3, min_periods=2).corr(RANK(v), pairwise=False)), 3) | h v | computable | medium | translated from GTJA report formula 32 — CORR window 3 (<5) uses an inline min_periods-safe trailing rolling corr since ops.TS_CORR floors min_periods at 5. |
| 33 | (-1 * TS_MIN(l, 5) + SHIFT(TS_MIN(l, 5), 5)) * RANK((TS_SUM(ret, 240) - TS_SUM(ret, 20)) / 220) * TS_RANK(v, 5) | l ret v | computable | high | translated from GTJA report formula 33 |
| 34 | TS_MEAN(c, 12) / c | c | computable | high | translated from GTJA report formula 34 |
| 35 | -1 * LESS(RANK(DECAYLINEAR(DELTA(o, 1), 15)), RANK(DECAYLINEAR(TS_CORR(v, o, 17), 7))) | o v | computable | high | translated from GTJA report formula 35 |
| 36 | RANK(TS_SUM(TS_CORR(RANK(v), RANK(vw), 6), 2)) | v vw | computable | high | translated from GTJA report formula 36 |
| 37 | -1 * RANK(TS_SUM(o, 5) * TS_SUM(ret, 5) - SHIFT(TS_SUM(o, 5) * TS_SUM(ret, 5), 10)) | o ret | computable | high | translated from GTJA report formula 37 |
| 38 | (-1 * DELTA(h, 2)).where(TS_SUM(h, 20) / 20 < h, 0.0) | h | computable | high | translated from GTJA report formula 38 |
| 39 | -1 * (RANK(DECAYLINEAR(DELTA(c, 2), 8)) - RANK(DECAYLINEAR(TS_CORR(vw * 0.3 + o * 0.7, TS_SUM(TS_MEAN(v, 180), 37), 14), 12))) | c vw o v | computable | high | translated from GTJA report formula 39 |
| 40 | TS_SUM(v.where(c > pc, 0.0), 26) / TS_SUM(v.where(c <= pc, 0.0), 26) * 100 | c v pc | computable | high | translated from GTJA report formula 40 |
| 41 | -1 * RANK(TS_MAX(DELTA(vw, 3), 5)) | vw | computable | medium | translated from GTJA report formula 41 — MAX(DELTA(VWAP,3),5) is TSMAX over a 5-bar window, not the elementwise maximum with the constant 5 (audit 2026-07-23). |
| 42 | -1 * RANK(TS_STD(h, 10)) * TS_CORR(h, v, 10) | h v | computable | high | translated from GTJA report formula 42 |
| 43 | TS_SUM(v.where(c > pc, (-v).where(c < pc, 0.0)), 6) | c v pc | computable | high | translated from GTJA report formula 43 |
| 44 | TS_RANK(DECAYLINEAR(TS_CORR(l, TS_MEAN(v, 10), 7), 6), 4) + TS_RANK(DECAYLINEAR(DELTA(vw, 3), 10), 15) | l v vw | computable | high | translated from GTJA report formula 44 |
| 45 | RANK(DELTA(c * 0.6 + o * 0.4, 1)) * RANK(TS_CORR(vw, TS_MEAN(v, 150), 15)) | c o vw v | computable | high | translated from GTJA report formula 45 |
| 46 | (TS_MEAN(c, 3) + TS_MEAN(c, 6) + TS_MEAN(c, 12) + TS_MEAN(c, 24)) / (4 * c) | c | computable | high | translated from GTJA report formula 46 |
| 47 | SMA_CN((TS_MAX(h, 6) - c) / (TS_MAX(h, 6) - TS_MIN(l, 6)) * 100, 9, 1) | h c l | computable | high | translated from GTJA report formula 47 |
| 48 | -1 * RANK(SIGN(c - SHIFT(c, 1)) + SIGN(SHIFT(c, 1) - SHIFT(c, 2)) + SIGN(SHIFT(c, 2) - SHIFT(c, 3))) * TS_SUM(v, 5) / TS_SUM(v, 20) | c v | computable | high | translated from GTJA report formula 48 |
| 49 | TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l < SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12) / (TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l < SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12) + TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l > SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12)) | h l | computable | medium | translated from GTJA report formula 49 |
| 50 | (TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l > SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12) - TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l < SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12)) / (TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l > SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12) + TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l < SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12)) | h l | computable | medium | translated from GTJA report formula 50 |
| 51 | TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l > SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12) / (TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l > SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12) + TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l < SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12)) | h l | computable | medium | translated from GTJA report formula 51 |
| 52 | TS_SUM(GREATER(h - SHIFT((h + l + c) / 3, 1), 0.0), 26) / TS_SUM(GREATER(SHIFT((h + l + c) / 3, 1) - l, 0.0), 26) * 100 | h l c | computable | high | translated from GTJA report formula 52 |
| 53 | COUNT(c > pc, 12) / 12 * 100 | c pc | computable | high | translated from GTJA report formula 53 |
| 54 | -1 * RANK(TS_STD(np.abs(c - o), 10) + (c - o) + TS_CORR(c, o, 10)) | c o | computable | low | translated from GTJA report formula 54 — GTJA #54 STD(ABS(CLOSE-OPEN)) has no explicit window in the report; we use a trailing 10-bar STD to keep the operator causal. |
| 55 | TS_SUM(16 * (c - pc + (c - o) / 2 + pc - SHIFT(o, 1)) / (np.abs(h - SHIFT(l, 1)) + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(l - pc) > np.abs(h - SHIFT(l, 1))) & (np.abs(l - pc) > np.abs(h - pc))), np.abs(l - pc) + np.abs(h - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(h - pc) > np.abs(l - pc)) & (np.abs(h - pc) > np.abs(h - SHIFT(l, 1)))), np.abs(h - pc) + np.abs(l - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4) * GREATER(np.abs(h - pc), np.abs(l - pc)), 20) | c o h l pc | computable | low | translated from GTJA report formula 55 |
| 56 | (RANK(o - TS_MIN(o, 12)) < RANK(RANK(TS_CORR(TS_SUM((h + l) / 2, 19), TS_SUM(TS_MEAN(v, 40), 19), 13)) ** 5)).astype(float) | o h l v | computable | medium | translated from GTJA report formula 56 |
| 57 | SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1) | c l h | computable | high | translated from GTJA report formula 57 |
| 58 | COUNT(c > pc, 20) / 20 * 100 | c pc | computable | high | translated from GTJA report formula 58 |
| 59 | TS_SUM((c - LESS(l, pc).where(c > pc, GREATER(h, pc))).where(c != pc, 0.0), 20) | c l h pc | computable | medium | translated from GTJA report formula 59 |
| 60 | TS_SUM(((c - l) - (h - c)) / (h - l) * v, 20) | c l h v | computable | high | translated from GTJA report formula 60 |
| 61 | -1 * GREATER(RANK(DECAYLINEAR(DELTA(vw, 1), 12)), RANK(DECAYLINEAR(RANK(TS_CORR(l, TS_MEAN(v, 80), 8)), 17))) | vw l v | computable | high | translated from GTJA report formula 61 |
| 62 | -1 * TS_CORR(h, RANK(v), 5) | h v | computable | high | translated from GTJA report formula 62 |
| 63 | SMA_CN(GREATER(c - pc, 0.0), 6, 1) / SMA_CN(np.abs(c - pc), 6, 1) * 100 | c pc | computable | high | translated from GTJA report formula 63 |
| 64 | -1 * GREATER(RANK(DECAYLINEAR(RANK(vw).rolling(4, min_periods=2).corr(RANK(v), pairwise=False), 4)), RANK(DECAYLINEAR(TS_MAX(RANK(c).rolling(4, min_periods=2).corr(RANK(TS_MEAN(v, 60)), pairwise=False), 13), 14))) | vw v c | computable | medium | translated from GTJA report formula 64 — CORR windows 4 (<5) use inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5); MAX(...,13) inside is TSMAX over 13 bars, the outer MAX(a,b) of two branches stays elementwise (audit 2026-07-23). |
| 65 | TS_MEAN(c, 6) / c | c | computable | high | translated from GTJA report formula 65 |
| 66 | (c - TS_MEAN(c, 6)) / TS_MEAN(c, 6) * 100 | c | computable | high | translated from GTJA report formula 66 |
| 67 | SMA_CN(GREATER(c - pc, 0.0), 24, 1) / SMA_CN(np.abs(c - pc), 24, 1) * 100 | c pc | computable | high | translated from GTJA report formula 67 |
| 68 | SMA_CN(((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / v, 15, 2) | h l v | computable | high | translated from GTJA report formula 68 |
| 69 | (((TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20) - TS_SUM(GREATER(o - l, o - SHIFT(o, 1)).where(o < SHIFT(o, 1), 0.0), 20)) / TS_SUM(GREATER(o - l, o - SHIFT(o, 1)).where(o < SHIFT(o, 1), 0.0), 20)).where(TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20) != TS_SUM(GREATER(o - l, o - SHIFT(o, 1)).where(o < SHIFT(o, 1), 0.0), 20), 0.0)).where(TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20) <= TS_SUM(GREATER(o - l, o - SHIFT(o, 1)).where(o < SHIFT(o, 1), 0.0), 20), (TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20) - TS_SUM(GREATER(o - l, o - SHIFT(o, 1)).where(o < SHIFT(o, 1), 0.0), 20)) / TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)) | o h l | computable | low | translated from GTJA report formula 69 |
| 70 | TS_STD(val, 6) | val | computable | high | translated from GTJA report formula 70 |
| 71 | (c - TS_MEAN(c, 24)) / TS_MEAN(c, 24) * 100 | c | computable | high | translated from GTJA report formula 71 |
| 72 | SMA_CN((TS_MAX(h, 6) - c) / (TS_MAX(h, 6) - TS_MIN(l, 6)) * 100, 15, 1) | h c l | computable | high | translated from GTJA report formula 72 |
| 73 | -1 * (TS_RANK(DECAYLINEAR(DECAYLINEAR(TS_CORR(c, v, 10), 16), 4), 5) - RANK(DECAYLINEAR(vw.rolling(4, min_periods=2).corr(TS_MEAN(v, 30), pairwise=False), 3))) | c v vw | computable | medium | translated from GTJA report formula 73 — CORR window 4 (<5) uses an inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). |
| 74 | RANK(TS_CORR(TS_SUM(l * 0.35 + vw * 0.65, 20), TS_SUM(TS_MEAN(v, 40), 20), 7)) + RANK(TS_CORR(RANK(vw), RANK(v), 6)) | l vw v | computable | high | translated from GTJA report formula 74 |
| 75 | COUNT((c > o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0) > 0, 50).div((bm < SHIFT(bm, 1)).astype(float).rolling(50, min_periods=10).sum(), axis=0) | c o bm | benchmark-adapt | medium | translated from GTJA report formula 75 — Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. |
| 76 | TS_STD(np.abs(c / pc - 1) / v, 20) / TS_MEAN(np.abs(c / pc - 1) / v, 20) | c pc v | computable | high | translated from GTJA report formula 76 |
| 77 | LESS(RANK(DECAYLINEAR((h + l) / 2 - vw, 20)), RANK(DECAYLINEAR(((h + l) / 2).rolling(3, min_periods=2).corr(TS_MEAN(v, 40), pairwise=False), 6))) | h l vw v | computable | medium | translated from GTJA report formula 77 — CORR window 3 (<5) uses an inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). |
| 78 | ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 12)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 12)), 12)) | h l c | computable | high | translated from GTJA report formula 78 |
| 79 | SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100 | c pc | computable | high | translated from GTJA report formula 79 |
| 80 | (v - SHIFT(v, 5)) / SHIFT(v, 5) * 100 | v | computable | high | translated from GTJA report formula 80 |
| 81 | SMA_CN(v, 21, 2) | v | computable | high | translated from GTJA report formula 81 |
| 82 | SMA_CN((TS_MAX(h, 6) - c) / (TS_MAX(h, 6) - TS_MIN(l, 6)) * 100, 20, 1) | h c l | computable | high | translated from GTJA report formula 82 |
| 83 | -1 * RANK(COVARIANCE(RANK(h), RANK(v), 5)) | h v | computable | high | translated from GTJA report formula 83 |
| 84 | TS_SUM(v.where(c > pc, (-v).where(c < pc, 0.0)), 20) | c v pc | computable | high | translated from GTJA report formula 84 |
| 85 | TS_RANK(v / TS_MEAN(v, 20), 20) * TS_RANK(-1 * DELTA(c, 7), 8) | v c | computable | high | translated from GTJA report formula 85 |
| 86 | (-1 * (c - SHIFT(c, 1))).where((SHIFT(c, 20) - SHIFT(c, 10)) / 10 - (SHIFT(c, 10) - c) / 10 >= 0, 1.0).where((SHIFT(c, 20) - SHIFT(c, 10)) / 10 - (SHIFT(c, 10) - c) / 10 <= 0.25, -1.0) | c | computable | medium | translated from GTJA report formula 86 |
| 87 | -1 * (RANK(DECAYLINEAR(DELTA(vw, 4), 7)) + TS_RANK(DECAYLINEAR((l - vw) / (o - (h + l) / 2), 11), 7)) | vw l o h | computable | high | translated from GTJA report formula 87 |
| 88 | (c - SHIFT(c, 20)) / SHIFT(c, 20) * 100 | c | computable | high | translated from GTJA report formula 88 |
| 89 | 2 * (SMA_CN(c, 13, 2) - SMA_CN(c, 27, 2) - SMA_CN(SMA_CN(c, 13, 2) - SMA_CN(c, 27, 2), 10, 2)) | c | computable | high | translated from GTJA report formula 89 |
| 90 | -1 * RANK(TS_CORR(RANK(vw), RANK(v), 5)) | vw v | computable | high | translated from GTJA report formula 90 |
| 91 | -1 * RANK(c - TS_MAX(c, 5)) * RANK(TS_CORR(TS_MEAN(v, 40), l, 5)) | c v l | computable | high | translated from GTJA report formula 91 |
| 92 | -1 * GREATER(RANK(DECAYLINEAR(DELTA(c * 0.35 + vw * 0.65, 2), 3)), TS_RANK(DECAYLINEAR(np.abs(TS_CORR(TS_MEAN(v, 180), c, 13)), 5), 15)) | c vw v | computable | high | translated from GTJA report formula 92 |
| 93 | TS_SUM(GREATER(o - l, o - SHIFT(o, 1)).where(o < SHIFT(o, 1), 0.0), 20) | o l | computable | high | translated from GTJA report formula 93 |
| 94 | TS_SUM(v.where(c > pc, (-v).where(c < pc, 0.0)), 30) | c v pc | computable | high | translated from GTJA report formula 94 |
| 95 | TS_STD(val, 20) | val | computable | high | translated from GTJA report formula 95 |
| 96 | SMA_CN(SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1), 3, 1) | c l h | computable | high | translated from GTJA report formula 96 |
| 97 | TS_STD(v, 10) | v | computable | high | translated from GTJA report formula 97 |
| 98 | (-1 * DELTA(c, 3)).where(DELTA(TS_SUM(c, 100) / 100, 100) / SHIFT(c, 100) > 0.05, -1 * (c - TS_MIN(c, 100))) | c | computable | medium | translated from GTJA report formula 98 |
| 99 | -1 * RANK(COVARIANCE(RANK(c), RANK(v), 5)) | c v | computable | high | translated from GTJA report formula 99 |
| 100 | TS_STD(v, 20) | v | computable | high | translated from GTJA report formula 100 |
| 101 | -1 * (RANK(TS_CORR(c, TS_SUM(TS_MEAN(v, 30), 37), 15)) < RANK(TS_CORR(RANK(h * 0.1 + vw * 0.9), RANK(v), 11))).astype(float) | c v h vw | computable | medium | translated from GTJA report formula 101 |
| 102 | SMA_CN(GREATER(v - SHIFT(v, 1), 0.0), 6, 1) / SMA_CN(np.abs(v - SHIFT(v, 1)), 6, 1) * 100 | v | computable | high | translated from GTJA report formula 102 |
| 103 | (20 - LOWDAY(l, 20)) / 20 * 100 | l | computable | medium | translated from GTJA report formula 103 |
| 104 | -1 * DELTA(TS_CORR(h, v, 5), 5) * RANK(TS_STD(c, 20)) | h v c | computable | high | translated from GTJA report formula 104 |
| 105 | -1 * TS_CORR(RANK(o), RANK(v), 10) | o v | computable | high | translated from GTJA report formula 105 |
| 106 | c - SHIFT(c, 20) | c | computable | high | translated from GTJA report formula 106 |
| 107 | -1 * RANK(o - SHIFT(h, 1)) * RANK(o - SHIFT(c, 1)) * RANK(o - SHIFT(l, 1)) | o h c l | computable | high | translated from GTJA report formula 107 |
| 108 | -1 * RANK(h - TS_MIN(h, 2)) ** RANK(TS_CORR(vw, TS_MEAN(v, 120), 6)) | h vw v | computable | high | translated from GTJA report formula 108 |
| 109 | SMA_CN(h - l, 10, 2) / SMA_CN(SMA_CN(h - l, 10, 2), 10, 2) | h l | computable | high | translated from GTJA report formula 109 |
| 110 | TS_SUM(GREATER(h - pc, 0.0), 20) / TS_SUM(GREATER(pc - l, 0.0), 20) * 100 | h c l pc | computable | high | translated from GTJA report formula 110 |
| 111 | SMA_CN(v * ((c - l) - (h - c)) / (h - l), 11, 2) - SMA_CN(v * ((c - l) - (h - c)) / (h - l), 4, 2) | v c l h | computable | high | translated from GTJA report formula 111 |
| 112 | (TS_SUM((c - pc).where(c > pc, 0.0), 12) - TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12)) / (TS_SUM((c - pc).where(c > pc, 0.0), 12) + TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12)) * 100 | c pc | computable | high | translated from GTJA report formula 112 |
| 113 | -1 * RANK(TS_SUM(SHIFT(c, 5), 20) / 20) * c.rolling(2, min_periods=2).corr(v, pairwise=False) * RANK(TS_SUM(c, 5).rolling(2, min_periods=2).corr(TS_SUM(c, 20), pairwise=False)) | c v | computable | medium | translated from GTJA report formula 113 — CORR window 2 (<5) uses inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). |
| 114 | RANK(SHIFT((h - l) / (TS_SUM(c, 5) / 5), 2)) * RANK(RANK(v)) / ((h - l) / (TS_SUM(c, 5) / 5) / (vw - c)) | h l c v vw | computable | high | translated from GTJA report formula 114 |
| 115 | RANK(TS_CORR(h * 0.9 + c * 0.1, TS_MEAN(v, 30), 10)) ** RANK(TS_CORR(TS_RANK((h + l) / 2, 4), TS_RANK(v, 10), 7)) | h c v l | computable | high | translated from GTJA report formula 115 |
| 116 | SLOPE_T(c, 20) | c | computable | high | translated from GTJA report formula 116 |
| 117 | TS_RANK(v, 32) * (1 - TS_RANK((c + h) - l, 16)) * (1 - TS_RANK(ret, 32)) | v c h l ret | computable | high | translated from GTJA report formula 117 |
| 118 | TS_SUM(h - o, 20) / TS_SUM(o - l, 20) * 100 | h o l | computable | high | translated from GTJA report formula 118 |
| 119 | RANK(DECAYLINEAR(TS_CORR(vw, TS_SUM(TS_MEAN(v, 5), 26), 5), 7)) - RANK(DECAYLINEAR(TS_RANK(TS_MIN(TS_CORR(RANK(o), RANK(TS_MEAN(v, 15)), 21), 9), 7), 8)) | vw v o | computable | high | translated from GTJA report formula 119 |
| 120 | RANK(vw - c) / RANK(vw + c) | vw c | computable | high | translated from GTJA report formula 120 |
| 121 | -1 * RANK(vw - TS_MIN(vw, 12)) ** TS_RANK(TS_CORR(TS_RANK(vw, 20), TS_RANK(TS_MEAN(v, 60), 2), 18), 3) | vw v | computable | high | translated from GTJA report formula 121 |
| 122 | (SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2) - SHIFT(SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2), 1)) / SHIFT(SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2), 1) | c | computable | high | translated from GTJA report formula 122 |
| 123 | -1 * (RANK(TS_CORR(TS_SUM((h + l) / 2, 20), TS_SUM(TS_MEAN(v, 60), 20), 9)) < RANK(TS_CORR(l, v, 6))).astype(float) | h l v | computable | medium | translated from GTJA report formula 123 |
| 124 | (c - vw) / DECAYLINEAR(RANK(TS_MAX(c, 30)), 2) | c vw | computable | high | translated from GTJA report formula 124 |
| 125 | RANK(DECAYLINEAR(TS_CORR(vw, TS_MEAN(v, 80), 17), 20)) / RANK(DECAYLINEAR(DELTA(c * 0.5 + vw * 0.5, 3), 16)) | vw v c | computable | high | translated from GTJA report formula 125 |
| 126 | (c + h + l) / 3 | c h l | computable | high | translated from GTJA report formula 126 |
| 127 | TS_MEAN((100 * (c - TS_MAX(c, 12)) / TS_MAX(c, 12)) ** 2, 12) ** 0.5 | c | computable | low | translated from GTJA report formula 127 — GTJA #127 MEAN has no explicit window in the report; we use a trailing 12-bar mean. |
| 128 | 100 - 100 / (1 + TS_SUM(((h + l + c) / 3 * v).where((h + l + c) / 3 > SHIFT((h + l + c) / 3, 1), 0.0), 14) / TS_SUM(((h + l + c) / 3 * v).where((h + l + c) / 3 < SHIFT((h + l + c) / 3, 1), 0.0), 14)) | h l c v | computable | high | translated from GTJA report formula 128 |
| 129 | TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12) | c pc | computable | high | translated from GTJA report formula 129 |
| 130 | RANK(DECAYLINEAR(TS_CORR((h + l) / 2, TS_MEAN(v, 40), 9), 10)) / RANK(DECAYLINEAR(TS_CORR(RANK(vw), RANK(v), 7), 3)) | h l v vw | computable | high | translated from GTJA report formula 130 |
| 131 | RANK(DELTA(vw, 1)) ** TS_RANK(TS_CORR(c, TS_MEAN(v, 50), 18), 18) | vw c v | computable | high | translated from GTJA report formula 131 |
| 132 | TS_MEAN(val, 20) | val | computable | high | translated from GTJA report formula 132 |
| 133 | (20 - HIGHDAY(h, 20)) / 20 * 100 - (20 - LOWDAY(l, 20)) / 20 * 100 | h l | computable | medium | translated from GTJA report formula 133 |
| 134 | (c - SHIFT(c, 12)) / SHIFT(c, 12) * v | c v | computable | high | translated from GTJA report formula 134 |
| 135 | SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1) | c | computable | high | translated from GTJA report formula 135 |
| 136 | -1 * RANK(DELTA(ret, 3)) * TS_CORR(o, v, 10) | ret o v | computable | high | translated from GTJA report formula 136 |
| 137 | 16 * (c - pc + (c - o) / 2 + pc - SHIFT(o, 1)) / (np.abs(h - SHIFT(l, 1)) + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(l - pc) > np.abs(h - SHIFT(l, 1))) & (np.abs(l - pc) > np.abs(h - pc))), np.abs(l - pc) + np.abs(h - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(h - pc) > np.abs(l - pc)) & (np.abs(h - pc) > np.abs(h - SHIFT(l, 1)))), np.abs(h - pc) + np.abs(l - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4) * GREATER(np.abs(h - pc), np.abs(l - pc)) | c o h l pc | computable | low | translated from GTJA report formula 137 |
| 138 | -1 * (RANK(DECAYLINEAR(DELTA(l * 0.7 + vw * 0.3, 3), 20)) - TS_RANK(DECAYLINEAR(TS_RANK(TS_CORR(TS_RANK(l, 8), TS_RANK(TS_MEAN(v, 60), 17), 5), 19), 16), 7)) | l vw v | computable | high | translated from GTJA report formula 138 |
| 139 | -1 * TS_CORR(o, v, 10) | o v | computable | high | translated from GTJA report formula 139 |
| 140 | LESS(RANK(DECAYLINEAR((RANK(o) + RANK(l)) - (RANK(h) + RANK(c)), 8)), TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 8), TS_RANK(TS_MEAN(v, 60), 20), 8), 7), 3)) | o l h c v | computable | high | translated from GTJA report formula 140 |
| 141 | -1 * RANK(TS_CORR(RANK(h), RANK(TS_MEAN(v, 15)), 9)) | h v | computable | high | translated from GTJA report formula 141 |
| 142 | -1 * RANK(TS_RANK(c, 10)) * RANK(DELTA(DELTA(c, 1), 1)) * RANK(TS_RANK(v / TS_MEAN(v, 20), 5)) | c v | computable | high | translated from GTJA report formula 142 |
| 143 | (1 + ((c - pc) / pc).where(c > pc, 0.0)).cumprod() | c pc | computable | low | translated from GTJA report formula 143 — GTJA #143 is SELF-recursive (path-dependent); realised as the causal cumulative product of up-day returns. |
| 144 | SUMIF(np.abs(c / pc - 1) / val, c < pc, 20) / COUNT(c < pc, 20) | c pc val | computable | high | translated from GTJA report formula 144 |
| 145 | (TS_MEAN(v, 9) - TS_MEAN(v, 26)) / TS_MEAN(v, 12) * 100 | v | computable | high | translated from GTJA report formula 145 |
| 146 | TS_MEAN((c - pc) / pc - SMA_CN((c - pc) / pc, 61, 2), 20) * ((c - pc) / pc - SMA_CN((c - pc) / pc, 61, 2)) / SMA_CN(SMA_CN((c - pc) / pc, 61, 2) ** 2, 60, 2) | c pc | computable | medium | translated from GTJA report formula 146 |
| 147 | SLOPE_T(TS_MEAN(c, 12), 12) | c | computable | high | translated from GTJA report formula 147 |
| 148 | -1 * (RANK(TS_CORR(o, TS_SUM(TS_MEAN(v, 60), 9), 6)) < RANK(o - TS_MIN(o, 14))).astype(float) | o v | computable | medium | translated from GTJA report formula 148 |
| 149 | REGBETA(ret, bmret, 252) | ret bmret | benchmark-adapt | low | translated from GTJA report formula 149 — regressor is the IMOEX RETURN (bmret), as in the source formula BANCHMARKINDEXCLOSE/DELAY(BANCHMARKINDEXCLOSE,1)-1; GTJA #149 additionally conditions on down-benchmark days (needs index open/close direction), so this stays an unconditional 252-day market beta. |
| 150 | (c + h + l) / 3 * v | c h l v | computable | high | translated from GTJA report formula 150 |
| 151 | SMA_CN(c - SHIFT(c, 20), 20, 1) | c | computable | high | translated from GTJA report formula 151 |
| 152 | SMA_CN(TS_MEAN(SHIFT(SMA_CN(SHIFT(c / SHIFT(c, 9), 1), 9, 1), 1), 12) - TS_MEAN(SHIFT(SMA_CN(SHIFT(c / SHIFT(c, 9), 1), 9, 1), 1), 26), 9, 1) | c | computable | high | translated from GTJA report formula 152 |
| 153 | (TS_MEAN(c, 3) + TS_MEAN(c, 6) + TS_MEAN(c, 12) + TS_MEAN(c, 24)) / 4 | c | computable | high | translated from GTJA report formula 153 |
| 154 | (vw - TS_MIN(vw, 16) < TS_CORR(vw, TS_MEAN(v, 180), 18)).astype(float) | vw v | computable | medium | translated from GTJA report formula 154 |
| 155 | SMA_CN(v, 13, 2) - SMA_CN(v, 27, 2) - SMA_CN(SMA_CN(v, 13, 2) - SMA_CN(v, 27, 2), 10, 2) | v | computable | high | translated from GTJA report formula 155 |
| 156 | -1 * GREATER(RANK(DECAYLINEAR(DELTA(vw, 5), 3)), RANK(DECAYLINEAR(-1 * DELTA(o * 0.15 + l * 0.85, 2) / (o * 0.15 + l * 0.85), 3))) | vw o l | computable | high | translated from GTJA report formula 156 |
| 157 | LESS(RANK(RANK(LOG(TS_MIN(RANK(RANK(-1 * RANK(DELTA(c - 1, 5)))), 2)))), 5) + TS_RANK(SHIFT(-1 * ret, 6), 5) | c ret | computable | medium | translated from GTJA report formula 157 — PROD and SUM over a window of 1 are identities (ops floor rolling min_periods at 2); collapsed to the inner term. |
| 158 | ((h - SMA_CN(c, 15, 2)) - (l - SMA_CN(c, 15, 2))) / c | h c l | computable | high | translated from GTJA report formula 158 |
| 159 | ((c - TS_SUM(LESS(l, pc), 6)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 6) * 12 * 24 + (c - TS_SUM(LESS(l, pc), 12)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 12) * 6 * 24 + (c - TS_SUM(LESS(l, pc), 24)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 24) * 6 * 24) * 100 / (6 * 12 + 6 * 24 + 12 * 24) | c l h pc | computable | high | translated from GTJA report formula 159 |
| 160 | SMA_CN(TS_STD(c, 20).where(c <= pc, 0.0), 20, 1) | c pc | computable | high | translated from GTJA report formula 160 |
| 161 | TS_MEAN(GREATER(GREATER(h - l, np.abs(pc - h)), np.abs(pc - l)), 12) | h l c pc | computable | high | translated from GTJA report formula 161 |
| 162 | (SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100 - TS_MIN(SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100, 12)) / (TS_MAX(SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100, 12) - TS_MIN(SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100, 12)) | c pc | computable | medium | translated from GTJA report formula 162 |
| 163 | RANK(-1 * ret * TS_MEAN(v, 20) * vw * (h - c)) | ret v vw h c | computable | high | translated from GTJA report formula 163 |
| 164 | SMA_CN(((1 / (c - pc)).where(c > pc, 1.0) - TS_MIN((1 / (c - pc)).where(c > pc, 1.0), 12)) / (h - l) * 100, 13, 2) | c pc h l | computable | medium | translated from GTJA report formula 164 |
| 165 | (TS_MAX((c - TS_MEAN(c, 48)).cumsum(), 48) - TS_MIN((c - TS_MEAN(c, 48)).cumsum(), 48)) / TS_STD(c, 48) | c | computable | low | translated from GTJA report formula 165 — GTJA #165 SUMAC realised as a causal cumulative sum; the report leaves the MAX/MIN window implicit, taken as 48. |
| 166 | -20 * (19 ** 1.5) * TS_SUM((ret - TS_MEAN(ret, 20)) ** 3, 20) / (19 * 18 * TS_SUM((ret - TS_MEAN(ret, 20)) ** 2, 20) ** 1.5) | ret | computable | low | translated from GTJA report formula 166 — GTJA #166 is a rolling return-skewness; realised with the standard sample-skewness cube numerator over 20 bars. |
| 167 | TS_SUM((c - pc).where(c > pc, 0.0), 12) | c pc | computable | high | translated from GTJA report formula 167 |
| 168 | -1 * v / TS_MEAN(v, 20) | v | computable | high | translated from GTJA report formula 168 |
| 169 | SMA_CN(TS_MEAN(SHIFT(SMA_CN(c - SHIFT(c, 1), 9, 1), 1), 12) - TS_MEAN(SHIFT(SMA_CN(c - SHIFT(c, 1), 9, 1), 1), 26), 10, 1) | c | computable | high | translated from GTJA report formula 169 |
| 170 | RANK(1 / c) * v / TS_MEAN(v, 20) * (h * RANK(h - c) / (TS_SUM(h, 5) / 5)) - RANK(vw - SHIFT(vw, 5)) | c v h vw | computable | high | translated from GTJA report formula 170 |
| 171 | -1 * (l - c) * o ** 5 / ((c - h) * c ** 5) | l c o h | computable | high | translated from GTJA report formula 171 |
| 172 | TS_MEAN(np.abs(TS_SUM((SHIFT(l, 1) - l).where(((SHIFT(l, 1) - l) > 0) & ((SHIFT(l, 1) - l) > (h - SHIFT(h, 1))), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14) - TS_SUM((h - SHIFT(h, 1)).where(((h - SHIFT(h, 1)) > 0) & ((h - SHIFT(h, 1)) > (SHIFT(l, 1) - l)), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14)) / (TS_SUM((SHIFT(l, 1) - l).where(((SHIFT(l, 1) - l) > 0) & ((SHIFT(l, 1) - l) > (h - SHIFT(h, 1))), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14) + TS_SUM((h - SHIFT(h, 1)).where(((h - SHIFT(h, 1)) > 0) & ((h - SHIFT(h, 1)) > (SHIFT(l, 1) - l)), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14)) * 100, 6) | h l c pc | computable | low | translated from GTJA report formula 172 |
| 173 | 3 * SMA_CN(c, 13, 2) - 2 * SMA_CN(SMA_CN(c, 13, 2), 13, 2) + SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2) | c | computable | high | translated from GTJA report formula 173 |
| 174 | SMA_CN(TS_STD(c, 20).where(c > pc, 0.0), 20, 1) | c pc | computable | high | translated from GTJA report formula 174 |
| 175 | TS_MEAN(GREATER(GREATER(h - l, np.abs(pc - h)), np.abs(pc - l)), 6) | h l c pc | computable | high | translated from GTJA report formula 175 |
| 176 | TS_CORR(RANK((c - TS_MIN(l, 12)) / (TS_MAX(h, 12) - TS_MIN(l, 12))), RANK(v), 6) | c l h v | computable | high | translated from GTJA report formula 176 |
| 177 | (20 - HIGHDAY(h, 20)) / 20 * 100 | h | computable | medium | translated from GTJA report formula 177 |
| 178 | (c - pc) / pc * v | c pc v | computable | high | translated from GTJA report formula 178 |
| 179 | RANK(vw.rolling(4, min_periods=2).corr(v, pairwise=False)) * RANK(TS_CORR(RANK(l), RANK(TS_MEAN(v, 50)), 12)) | vw v l | computable | medium | translated from GTJA report formula 179 — CORR window 4 (<5) uses an inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). |
| 180 | ((-1 * TS_RANK(np.abs(DELTA(c, 7)), 60)) * SIGN(DELTA(c, 7))).where(TS_MEAN(v, 20) < v, -1 * v) | v c | computable | high | translated from GTJA report formula 180 |
| 181 | TS_SUM((ret - TS_MEAN(ret, 20)).sub((bm - TS_MEAN(bm, 20)) ** 2, axis=0), 20).div(TS_SUM((bm - TS_MEAN(bm, 20)) ** 3, 20), axis=0) | ret bm | benchmark-adapt | low | translated from GTJA report formula 181 — GTJA #181 measures stock return dispersion against the benchmark; realised on IMOEX (bm) as the CSI300 substitute. |
| 182 | COUNT(((c > o).mul((bm > SHIFT(bm, 1)).astype(float), axis=0) + (c < o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0)) > 0, 20) / 20 | c o bm | benchmark-adapt | medium | translated from GTJA report formula 182 — Benchmark index up/down (BANCHMARKINDEXCLOSE vs BANCHMARKINDEXOPEN) needs the index open which MOEX lacks; approximated on IMOEX as bm > SHIFT(bm, 1) / bm < SHIFT(bm, 1). |
| 183 | (TS_MAX((c - TS_MEAN(c, 24)).cumsum(), 24) - TS_MIN((c - TS_MEAN(c, 24)).cumsum(), 24)) / TS_STD(c, 24) | c | computable | low | translated from GTJA report formula 183 — GTJA #183 SUMAC realised as a causal cumulative sum; report window for MAX/MIN taken as 24. |
| 184 | RANK(TS_CORR(SHIFT(o - c, 1), c, 200)) + RANK(o - c) | o c | computable | high | translated from GTJA report formula 184 |
| 185 | RANK(-1 * (1 - o / c) ** 2) | o c | computable | high | translated from GTJA report formula 185 |
| 186 | (TS_MEAN(np.abs(TS_SUM((SHIFT(l, 1) - l).where(((SHIFT(l, 1) - l) > 0) & ((SHIFT(l, 1) - l) > (h - SHIFT(h, 1))), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14) - TS_SUM((h - SHIFT(h, 1)).where(((h - SHIFT(h, 1)) > 0) & ((h - SHIFT(h, 1)) > (SHIFT(l, 1) - l)), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14)) / (TS_SUM((SHIFT(l, 1) - l).where(((SHIFT(l, 1) - l) > 0) & ((SHIFT(l, 1) - l) > (h - SHIFT(h, 1))), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14) + TS_SUM((h - SHIFT(h, 1)).where(((h - SHIFT(h, 1)) > 0) & ((h - SHIFT(h, 1)) > (SHIFT(l, 1) - l)), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14)) * 100, 6) + SHIFT(TS_MEAN(np.abs(TS_SUM((SHIFT(l, 1) - l).where(((SHIFT(l, 1) - l) > 0) & ((SHIFT(l, 1) - l) > (h - SHIFT(h, 1))), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14) - TS_SUM((h - SHIFT(h, 1)).where(((h - SHIFT(h, 1)) > 0) & ((h - SHIFT(h, 1)) > (SHIFT(l, 1) - l)), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14)) / (TS_SUM((SHIFT(l, 1) - l).where(((SHIFT(l, 1) - l) > 0) & ((SHIFT(l, 1) - l) > (h - SHIFT(h, 1))), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14) + TS_SUM((h - SHIFT(h, 1)).where(((h - SHIFT(h, 1)) > 0) & ((h - SHIFT(h, 1)) > (SHIFT(l, 1) - l)), 0.0), 14) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 14)) * 100, 6), 6)) / 2 | h l c pc | computable | low | translated from GTJA report formula 186 |
| 187 | TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20) | o h | computable | high | translated from GTJA report formula 187 |
| 188 | (h - l - SMA_CN(h - l, 11, 2)) / SMA_CN(h - l, 11, 2) * 100 | h l | computable | high | translated from GTJA report formula 188 |
| 189 | TS_MEAN(np.abs(c - TS_MEAN(c, 6)), 6) | c | computable | high | translated from GTJA report formula 189 |
| 190 | LOG((COUNT(c / pc - 1 > (c / SHIFT(c, 19)) ** (1 / 20) - 1, 20) - 1) * SUMIF((c / pc - 1 - ((c / SHIFT(c, 19)) ** (1 / 20) - 1)) ** 2, c / pc - 1 < (c / SHIFT(c, 19)) ** (1 / 20) - 1, 20) / (COUNT(c / pc - 1 < (c / SHIFT(c, 19)) ** (1 / 20) - 1, 20) * SUMIF((c / pc - 1 - ((c / SHIFT(c, 19)) ** (1 / 20) - 1)) ** 2, c / pc - 1 > (c / SHIFT(c, 19)) ** (1 / 20) - 1, 20))) | c pc | computable | medium | translated from GTJA report formula 190 |
| 191 | TS_CORR(TS_MEAN(v, 20), l, 5) + (h + l) / 2 - c | v l h c | computable | high | translated from GTJA report formula 191 |

## Summary

- Total formulas: **191**
- computable: **186**
- benchmark-adapt: **5** (#30, #75, #149, #181, #182)
- inapplicable-missing-field: **0** (none)
- low-confidence (cross-check priority for Plan 04-05): #4, #30, #54, #55, #69, #127, #137, #143, #149, #165, #166, #172, #181, #183, #186

GTJA-191 uses no industry or market-cap fields, so there are no industry/cap stubs (unlike Alpha101).
