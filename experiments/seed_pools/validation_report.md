# Seed-pool transfer validation report (Alpha158 / Alpha101 / Alpha191)

Generated: 2026-07-17T04:20:30Z | panel: train+warmup (46417 rows, 1707 dates, 32 names) | coverage_min=0.5 nan_frac_max=0.5

Both static gates run on the source of every generated file: gate 1 = leakcheck.scan_source (case-sensitive) inside check_factor_code with prefix-replay; gate 2 = gigaevo DANGEROUS_PATTERNS compiled with re.IGNORECASE.

## Totals

| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| 450 | 417 | 14 | 19 | 0 | 0 | 0 |

## alpha158

| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| 158 | 158 | 0 | 0 | 0 | 0 | 0 |

Gate summary: leakcheck (scan+replay) PASS on all applicable files; DANGEROUS_PATTERNS PASS on all files.

Non-finite cells (counted, folded into coverage as dead cells): `seed_a158_cord5`=4, `seed_a158_corr10`=1, `seed_a158_corr5`=6

## alpha101

| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| 101 | 78 | 4 | 19 | 0 | 0 | 0 |

Gate summary: leakcheck (scan+replay) PASS on all applicable files; DANGEROUS_PATTERNS PASS on all files.

Inapplicable (19, by name):
- `seed_a101_048` — industry classification
- `seed_a101_056` — market cap
- `seed_a101_058` — industry classification
- `seed_a101_059` — industry classification
- `seed_a101_063` — industry classification
- `seed_a101_067` — industry classification
- `seed_a101_069` — industry classification
- `seed_a101_070` — industry classification
- `seed_a101_076` — industry classification
- `seed_a101_079` — industry classification
- `seed_a101_080` — industry classification
- `seed_a101_082` — industry classification
- `seed_a101_087` — industry classification
- `seed_a101_089` — industry classification
- `seed_a101_090` — industry classification
- `seed_a101_091` — industry classification
- `seed_a101_093` — industry classification
- `seed_a101_097` — industry classification
- `seed_a101_100` — industry classification

High-NaN (4 — sparse but executed; not failures):

| formula | coverage | nan_frac | n_inf |
|---------|---------:|---------:|------:|
| `seed_a101_003` | 0.258 | 0.740 | 12369 |
| `seed_a101_092` | 0.007 | 0.993 | 0 |
| `seed_a101_096` | 0.000 | 1.000 | 0 |
| `seed_a101_098` | 0.243 | 0.757 | 0 |

Non-finite cells (counted, folded into coverage as dead cells): `seed_a101_003`=12369, `seed_a101_044`=1587, `seed_a101_045`=211, `seed_a101_055`=2524, `seed_a101_083`=16, `seed_a101_084`=380

## alpha191

| count | valid | high-NaN | inapplicable | errors | leak_fail | dangerous_fail |
|------:|------:|---------:|-------------:|-------:|----------:|---------------:|
| 191 | 181 | 10 | 0 | 0 | 0 | 0 |

Gate summary: leakcheck (scan+replay) PASS on all applicable files; DANGEROUS_PATTERNS PASS on all files.

High-NaN (10 — sparse but executed; not failures):

| formula | coverage | nan_frac | n_inf |
|---------|---------:|---------:|------:|
| `seed_a191_036` | 0.143 | 0.856 | 0 |
| `seed_a191_064` | 0.000 | 1.000 | 0 |
| `seed_a191_074` | 0.456 | 0.527 | 0 |
| `seed_a191_090` | 0.497 | 0.482 | 0 |
| `seed_a191_105` | 0.258 | 0.740 | 12369 |
| `seed_a191_119` | 0.245 | 0.746 | 0 |
| `seed_a191_130` | 0.143 | 0.855 | 0 |
| `seed_a191_138` | 0.053 | 0.941 | 0 |
| `seed_a191_141` | 0.369 | 0.623 | 0 |
| `seed_a191_179` | 0.291 | 0.708 | 0 |

Non-finite cells (counted, folded into coverage as dead cells): `seed_a191_001`=2, `seed_a191_002`=26, `seed_a191_017`=718, `seed_a191_040`=39, `seed_a191_062`=1587, `seed_a191_080`=95, `seed_a191_105`=12369, `seed_a191_113`=211, `seed_a191_114`=16, `seed_a191_145`=16, `seed_a191_164`=14123, `seed_a191_171`=2935, `seed_a191_176`=2524, `seed_a191_191`=4

## Cross-check vs reimplemented reference (27 formulas, 0 failures)

Method: Reference values computed by a private, uncommitted pandas-2 scratch port that reimplements each formula's mathematics from its source (qlib Alpha158DL.get_feature_config expressions; Kakushadze 2016 arXiv:1601.00991 Appendix A; GTJA report formulas per the committed inventory interpretation). Correlations/covariances/betas use masked moments, WMA uses explicit shift-weight sums, conditionals use np.where — independent code paths from helper.py / seed_pools.ops. The unlicensed wpwpwp reference code was NOT used and is NOT vendored.

min_periods alignment: Mirrors the frozen pool convention (rolling stats max(2, n//2); corr/cov/beta max(5, n//2); WMA full window) so availability masks align; disclosed here because it is a windowing policy, not formula mathematics.

SMA exclusion: SMA_CN-based formulas are deliberately excluded from the exact cross-check (RESEARCH Pitfall 2: the true GTJA recursion diverges from any ewm approximation); none of the 27 selected formulas use SMA_CN.

As-of dates (fixed, live names of each date): 2019-12-24, 2019-12-25, 2019-12-26, 2019-12-27, 2019-12-30

| pool | formula | confidence | n | max_abs_diff | max_rel_diff | status |
|------|---------|-----------|--:|-------------:|-------------:|--------|
| alpha158 | `seed_a158_kmid.py` — KMID = ($close-$open)/$open | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha158 | `seed_a158_ma20.py` — MA20 = Mean($close,20)/$close | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha158 | `seed_a158_std20.py` — STD20 = Std($close,20)/$close | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha158 | `seed_a158_roc10.py` — ROC10 = Ref($close,10)/$close | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha158 | `seed_a158_rsv5.py` — RSV5 = ($close-Min($low,5))/(Max($high,5)-Min($low,5)+1e-12) | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha158 | `seed_a158_qtlu5.py` — QTLU5 = Quantile($close,5,0.8)/$close | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_006.py` — Alpha#6 = -1*correlation(open,volume,10) | high | 160 | 6.361e-11 | 1.130e-10 | ok |
| alpha101 | `seed_a101_012.py` — Alpha#12 = sign(delta(volume,1))*(-1*delta(close,1)) | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_033.py` — Alpha#33 = rank(-1*((1-(open/close))^1)) | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_041.py` — Alpha#41 = ((high*low)^0.5)-vwap | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_054.py` — Alpha#54 = (-1*((low-close)*(open^5)))/((low-high)*(close^5)) | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha101 | `seed_a101_101.py` — Alpha#101 = (close-open)/((high-low)+.001) | high | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_004.py` — GTJA #4 (volume/band conditional) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_030.py` — GTJA #30 adapted: WMA((ret - beta60*bm)^2, 20) on IMOEX market model | low | 160 | 6.939e-18 | 7.240e-16 | ok |
| alpha191 | `seed_a191_054.py` — GTJA #54 = -1*RANK(STD(ABS(c-o),10)+(c-o)+CORR(c,o,10)) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_055.py` — GTJA #55 = SUM(inner137, 20) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_137.py` — GTJA #137 (16*(...)/TR-part*GREATER) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_069.py` — GTJA #69 (DTM/DBM conditional ratio) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_127.py` — GTJA #127 = MEAN((100*(c-MAX(c,12))/MAX(c,12))^2,12)^0.5 | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_143.py` — GTJA #143 = cumprod(1 + up-day return) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_149.py` — GTJA #149 adapted: 252-day IMOEX beta | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_165.py` — GTJA #165 = (MAX(SUMAC,48)-MIN(SUMAC,48))/STD(c,48) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_166.py` — GTJA #166 (rolling 20-bar return skewness form) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_172.py` — GTJA #172 = MEAN(ABS(...DMI...)*100, 6) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_186.py` — GTJA #186 = (ADX + DELAY(ADX,6))/2 | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_183.py` — GTJA #183 = (MAX(SUMAC,24)-MIN(SUMAC,24))/STD(c,24) | low | 160 | 0.000e+00 | 0.000e+00 | ok |
| alpha191 | `seed_a191_181.py` — GTJA #181 adapted: SUM(dev - bdev^2, 20) / SUM(bdev^3, 20) on IMOEX | low | 160 | 0.000e+00 | 0.000e+00 | ok |

## Notes (accepted conventions)

- alpha158 RANK{5,10,20,30,60}: helper.TS_RANK is a weak rank (share of window values <= current); qlib uses the pandas average rank. Independent verification showed the numeric divergence vs qlib occurs ONLY inside rolling windows containing tied prices (100% of diffs in tied windows, 0 diffs outside ties). helper.py is frozen and shared with the 60 live evolution seeds — accepted convention, verdicts for these 5 stand.
- alpha158 corr5 (6 cells), cord5 (4), corr10 (1): isolated +/-inf cells from zero-variance rolling-correlation edge cases (~46k live cells per formula, RESEARCH Pitfall 5). The harness counts them per formula (n_inf) and folds them into coverage as dead cells; they sit far below any high-NaN threshold.
- alpha101: the 19 inapplicable-missing-field stubs (18 industry-neutralised formulas + 1 market-cap formula, #56) are declared in src/seed_pools/alpha101/index.json; they execute (all-NaN wide frame) and are classified, never counted as errors.
- alpha191: 5 benchmark-adapt formulas (#30, #75, #149, #181, #182) approximate the GTJA CSI300 benchmark with IMOEX per the committed inventory (experiments/seed_pools/alpha191_formula_inventory.md); 0 inapplicable formulas — GTJA-191 uses no industry/cap fields.
