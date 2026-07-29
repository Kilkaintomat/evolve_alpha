# Seed-pool transfer validation report (Alpha158 / Alpha101 / Alpha191)

Generated: 2026-07-28T23:19:34Z | panel: train+warmup (139834 rows, 2499 dates, 66 names) | coverage_min=0.5 nan_frac_max=0.5

Both static gates run on the source of every generated file: gate 1 = leakcheck.scan_source (case-sensitive) inside check_factor_code with prefix-replay; gate 2 = gigaevo DANGEROUS_PATTERNS compiled with re.IGNORECASE.

## Totals

| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| 450 | 438 | 12 | 0 | 0 | 0 | 0 |

## alpha158

| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| 158 | 158 | 0 | 0 | 0 | 0 | 0 |

Gate summary: leakcheck (scan+replay) PASS on all applicable files; DANGEROUS_PATTERNS PASS on all files.

Non-finite cells (counted, folded into coverage as dead cells): `seed_a158_cord5`=10, `seed_a158_corr10`=2, `seed_a158_corr5`=12

## alpha101

| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| 101 | 95 | 6 | 0 | 0 | 0 | 0 |

Gate summary: leakcheck (scan+replay) PASS on all applicable files; DANGEROUS_PATTERNS PASS on all files.

High-NaN (6 — sparse but executed; not failures):

| formula | coverage | nan_frac | n_inf |
|---------|---------:|---------:|------:|
| `seed_a101_003` | 0.434 | 0.568 | 37723 |
| `seed_a101_092` | 0.036 | 0.963 | 0 |
| `seed_a101_096` | 0.001 | 0.999 | 0 |
| `seed_a101_097` | 0.056 | 0.944 | 0 |
| `seed_a101_098` | 0.464 | 0.536 | 0 |
| `seed_a101_100` | 0.236 | 0.760 | 0 |

Non-finite cells (counted, folded into coverage as dead cells): `seed_a101_002`=1, `seed_a101_003`=37723, `seed_a101_022`=2, `seed_a101_044`=3139, `seed_a101_045`=616, `seed_a101_055`=3680, `seed_a101_083`=16, `seed_a101_084`=1916

## alpha191

| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| 191 | 185 | 6 | 0 | 0 | 0 | 0 |

Gate summary: leakcheck (scan+replay) PASS on all applicable files; DANGEROUS_PATTERNS PASS on all files.

High-NaN (6 — sparse but executed; not failures):

| formula | coverage | nan_frac | n_inf |
|---------|---------:|---------:|------:|
| `seed_a191_036` | 0.285 | 0.717 | 0 |
| `seed_a191_064` | 0.001 | 0.999 | 0 |
| `seed_a191_105` | 0.434 | 0.568 | 37723 |
| `seed_a191_119` | 0.476 | 0.524 | 0 |
| `seed_a191_130` | 0.289 | 0.712 | 0 |
| `seed_a191_138` | 0.049 | 0.952 | 0 |

Non-finite cells (counted, folded into coverage as dead cells): `seed_a191_001`=1, `seed_a191_002`=26, `seed_a191_017`=3038, `seed_a191_040`=43, `seed_a191_062`=3139, `seed_a191_080`=129, `seed_a191_104`=2, `seed_a191_105`=37723, `seed_a191_113`=616, `seed_a191_114`=16, `seed_a191_145`=16, `seed_a191_164`=32768, `seed_a191_171`=6620, `seed_a191_176`=3680, `seed_a191_191`=8

## Cross-check vs reimplemented reference (27 formulas, 0 failures)

Method: Значения посчитаны независимой реализацией операторов на numpy (sliding_window_view + np.nan*, явные маски и моменты для корреляций, бет и взвешенных средних): другой код и другой алгоритм, чем pandas.rolling в helper.py и seed_pools.ops. Формулы alpha158 записаны из qlib Alpha158DL.get_feature_config, alpha101 из Kakushadze 2016 (arXiv:1601.00991, Appendix A), GTJA взяты выражением из committed alpha191_formula_inventory.md. Код референса лежит в scripts/gen_cross_check_reference.py.

min_periods alignment: Повторяет соглашение пула: скользящие статистики max(2, n//2), корреляции, ковариации и беты max(5, n//2), DECAYLINEAR, WMA и TS_RANK полное окно. Это политика окон, а не математика формул.

SMA exclusion: Формулы на SMA_CN в сверку не берутся (рекурсия GTJA расходится с любым ewm-приближением); среди выбранных формул их нет.

As-of dates (fixed, live names of each date): 2019-12-24, 2019-12-25, 2019-12-26, 2019-12-27, 2019-12-30

| pool | formula | confidence | n | max_abs_diff | max_rel_diff | status |
|------|---------|-----------|--:|-------------:|-------------:|--------|
| alpha158 | `seed_a158_kmid.py` — KMID = ($close-$open)/$open | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha158 | `seed_a158_ma20.py` — MA20 = Mean($close,20)/$close | high | 280 | 3.331e-16 | 3.495e-16 | ok |
| alpha158 | `seed_a158_std20.py` — STD20 = Std($close,20)/$close | high | 280 | 2.383e-13 | 2.406e-11 | ok |
| alpha158 | `seed_a158_roc10.py` — ROC10 = Ref($close,10)/$close | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha158 | `seed_a158_rsv5.py` — RSV5 = ($close-Min($low,5))/(Max($high,5)-Min($low,5)+1e-12) | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha158 | `seed_a158_qtlu5.py` — QTLU5 = Quantile($close,5,0.8)/$close | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_006.py` — Alpha#6 = -1*correlation(open,volume,10) | high | 280 | 8.622e-11 | 2.320e-10 | ok |
| alpha101 | `seed_a101_012.py` — Alpha#12 = sign(delta(volume,1))*(-1*delta(close,1)) | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_033.py` — Alpha#33 = rank(-1*((1-(open/close))^1)) | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_041.py` — Alpha#41 = ((high*low)^0.5)-vwap | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_054.py` — Alpha#54 = (-1*((low-close)*(open^5)))/((low-high)*(close^5)) | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_101.py` — Alpha#101 = (close-open)/((high-low)+.001) | high | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_004.py` — GTJA #4 (volume/band conditional) | low | 330 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_030.py` — GTJA #30 adapted: WMA((ret - beta60*bm)^2, 20) on IMOEX market model | low | 280 | 4.337e-19 | 5.267e-16 | ok |
| alpha191 | `seed_a191_054.py` — GTJA #54 = -1*RANK(STD(ABS(c-o),10)+(c-o)+CORR(c,o,10)) | low | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_055.py` — GTJA #55 = SUM(inner137, 20) | low | 280 | 8.004e-11 | 7.520e-13 | ok |
| alpha191 | `seed_a191_137.py` — GTJA #137 (16*(...)/TR-part*GREATER) | low | 280 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_069.py` — GTJA #69 (DTM/DBM conditional ratio) | low | 330 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_127.py` — GTJA #127 = MEAN((100*(c-MAX(c,12))/MAX(c,12))^2,12)^0.5 | low | 280 | 5.196e-14 | 5.699e-13 | ok |
| alpha191 | `seed_a191_143.py` — GTJA #143 = cumprod(1 + up-day return) | low | 330 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_149.py` — GTJA #149 adapted: 252-day IMOEX beta | low | 285 | 4.441e-16 | 1.956e-15 | ok |
| alpha191 | `seed_a191_165.py` — GTJA #165 = (MAX(SUMAC,48)-MIN(SUMAC,48))/STD(c,48) | low | 280 | 1.778e-09 | 2.271e-11 | ok |
| alpha191 | `seed_a191_166.py` — GTJA #166 (rolling 20-bar return skewness form) | low | 280 | 6.474e-12 | 2.456e-11 | ok |
| alpha191 | `seed_a191_172.py` — GTJA #172 = MEAN(ABS(...DMI...)*100, 6) | low | 280 | 2.842e-14 | 1.436e-15 | ok |
| alpha191 | `seed_a191_186.py` — GTJA #186 = (ADX + DELAY(ADX,6))/2 | low | 280 | 2.132e-14 | 7.113e-16 | ok |
| alpha191 | `seed_a191_183.py` — GTJA #183 = (MAX(SUMAC,24)-MIN(SUMAC,24))/STD(c,24) | low | 280 | 1.395e-09 | 9.144e-11 | ok |
| alpha191 | `seed_a191_181.py` — GTJA #181 adapted: SUM(dev - bdev^2, 20) / SUM(bdev^3, 20) on IMOEX | low | 280 | 5.898e-17 | 2.893e-15 | ok |

## Notes (accepted conventions)

- alpha158 RANK{5,10,20,30,60}: helper.TS_RANK is a weak rank (share of window values <= current); qlib uses the pandas average rank. Independent verification showed the numeric divergence vs qlib occurs ONLY inside rolling windows containing tied prices (100% of diffs in tied windows, 0 diffs outside ties). helper.py is frozen and shared with the 60 live evolution seeds — accepted convention, verdicts for these 5 stand.
- alpha158 corr5 (6 cells), cord5 (4), corr10 (1): isolated +/-inf cells from zero-variance rolling-correlation edge cases (~46k live cells per formula, RESEARCH Pitfall 5). The harness counts them per formula (n_inf) and folds them into coverage as dead cells; they sit far below any high-NaN threshold.
- alpha101: the 19 inapplicable-missing-field stubs (18 industry-neutralised formulas + 1 market-cap formula, #56) are declared in src/seed_pools/alpha101/index.json; they execute (all-NaN wide frame) and are classified, never counted as errors.
- alpha191: 5 benchmark-adapt formulas (#30, #75, #149, #181, #182) approximate the GTJA CSI300 benchmark with IMOEX per the committed inventory (experiments/seed_pools/alpha191_formula_inventory.md); 0 inapplicable formulas — GTJA-191 uses no industry/cap fields.
