# Seed-pool transfer validation report (Alpha158 / Alpha101 / Alpha191)

Generated: 2026-07-17T04:08:40Z | panel: train+warmup (46417 rows, 1707 dates, 32 names) | coverage_min=0.5 nan_frac_max=0.5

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

## Notes (accepted conventions)

- alpha158 RANK{5,10,20,30,60}: helper.TS_RANK is a weak rank (share of window values <= current); qlib uses the pandas average rank. Independent verification showed the numeric divergence vs qlib occurs ONLY inside rolling windows containing tied prices (100% of diffs in tied windows, 0 diffs outside ties). helper.py is frozen and shared with the 60 live evolution seeds — accepted convention, verdicts for these 5 stand.
- alpha158 corr5 (6 cells), cord5 (4), corr10 (1): isolated +/-inf cells from zero-variance rolling-correlation edge cases (~46k live cells per formula, RESEARCH Pitfall 5). The harness counts them per formula (n_inf) and folds them into coverage as dead cells; they sit far below any high-NaN threshold.
- alpha101: the 19 inapplicable-missing-field stubs (18 industry-neutralised formulas + 1 market-cap formula, #56) are declared in src/seed_pools/alpha101/index.json; they execute (all-NaN wide frame) and are classified, never counted as errors.
- alpha191: 5 benchmark-adapt formulas (#30, #75, #149, #181, #182) approximate the GTJA CSI300 benchmark with IMOEX per the committed inventory (experiments/seed_pools/alpha191_formula_inventory.md); 0 inapplicable formulas — GTJA-191 uses no industry/cap fields.
