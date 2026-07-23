# DEDUP_REPORT — alpha_448

Generated: 2026-07-23T10:03:00

Structural dedup (exact canonical-AST signature of `entrypoint` + referenced helpers; locals renamed positionally; constants/operators literal). alpha158 is the base (priority 1) and kept in full; only alpha101/alpha191 factors that structurally duplicate an already-kept factor are removed.

## Counts

| pool | input | kept | dropped |
|---|---|---|---|
| alpha158 | 158 | 158 | 0 |
| alpha101 | 101 | 101 | 0 |
| alpha191 | 191 | 189 | 2 |
| **total** | **450** | **448** | **2** |

## Removed structural duplicates (2)

Each removed factor is byte-for-formula identical (canonical) to the kept one:

| removed | duplicate of (kept) |
|---|---|
| seed_a191_013.py [alpha191] | seed_a101_041.py [alpha101] |
| seed_a191_120.py [alpha191] | seed_a101_042.py [alpha101] |

## Sign / affine-equal pairs — report only, NOT removed (0)

Pairs whose `entrypoint` is identical after peeling a leading sign or affine wrapper on the returned expression (`f` vs `-f`, `RANK(x)` vs `RANK(x)-0.5`). Same information up to orientation/scale; enable folding if you want them merged too.

None.

## Top structural near-duplicate pairs 0.8 <= sim < 1.0 — report only (40 shown)

Jaccard similarity over canonical-AST node/name/const features. Candidates for manual review; not auto-removed (a fuzzy threshold would wrongly collapse window families).

| sim | a | b | cross-family |
|---|---|---|---|
| 0.969 | seed_a101_020.py [alpha101] | seed_a191_107.py [alpha191] | yes |
| 0.968 | seed_a101_011.py [alpha101] | seed_a191_007.py [alpha191] | yes |
| 0.939 | seed_a101_022.py [alpha101] | seed_a191_104.py [alpha191] | yes |
| 0.933 | seed_a101_026.py [alpha101] | seed_a191_005.py [alpha191] | yes |
| 0.933 | seed_a101_033.py [alpha101] | seed_a191_185.py [alpha191] | yes |
| 0.931 | seed_a158_kmid2.py [alpha158] | seed_a101_101.py [alpha101] | yes |
| 0.931 | seed_a101_040.py [alpha101] | seed_a191_042.py [alpha191] | yes |
| 0.931 | seed_a101_050.py [alpha101] | seed_a191_016.py [alpha191] | yes |
| 0.929 | seed_a101_003.py [alpha101] | seed_a191_105.py [alpha191] | yes |
| 0.929 | seed_a101_013.py [alpha101] | seed_a191_099.py [alpha191] | yes |
| 0.929 | seed_a101_016.py [alpha101] | seed_a191_083.py [alpha191] | yes |
| 0.929 | seed_a101_044.py [alpha101] | seed_a191_062.py [alpha191] | yes |
| 0.926 | seed_a101_006.py [alpha101] | seed_a191_139.py [alpha191] | yes |
| 0.917 | seed_a158_kmid.py [alpha158] | seed_a191_015.py [alpha191] | yes |
| 0.913 | seed_a158_roc20.py [alpha158] | seed_a191_135.py [alpha191] | yes |
| 0.909 | seed_a158_beta5.py [alpha158] | seed_a191_018.py [alpha191] | yes |
| 0.909 | seed_a158_ma10.py [alpha158] | seed_a191_034.py [alpha191] | yes |
| 0.909 | seed_a158_ma10.py [alpha158] | seed_a191_065.py [alpha191] | yes |
| 0.909 | seed_a158_ma20.py [alpha158] | seed_a191_034.py [alpha191] | yes |
| 0.909 | seed_a158_ma20.py [alpha158] | seed_a191_065.py [alpha191] | yes |
| 0.909 | seed_a158_ma30.py [alpha158] | seed_a191_034.py [alpha191] | yes |
| 0.909 | seed_a158_ma30.py [alpha158] | seed_a191_065.py [alpha191] | yes |
| 0.909 | seed_a158_ma5.py [alpha158] | seed_a191_018.py [alpha191] | yes |
| 0.909 | seed_a158_ma5.py [alpha158] | seed_a191_034.py [alpha191] | yes |
| 0.909 | seed_a158_ma5.py [alpha158] | seed_a191_065.py [alpha191] | yes |
| 0.909 | seed_a158_ma60.py [alpha158] | seed_a191_034.py [alpha191] | yes |
| 0.909 | seed_a158_ma60.py [alpha158] | seed_a191_065.py [alpha191] | yes |
| 0.909 | seed_a158_resi5.py [alpha158] | seed_a191_018.py [alpha191] | yes |
| 0.909 | seed_a158_roc10.py [alpha158] | seed_a191_018.py [alpha191] | yes |
| 0.909 | seed_a158_roc20.py [alpha158] | seed_a191_018.py [alpha191] | yes |
| 0.909 | seed_a158_roc20.py [alpha158] | seed_a191_106.py [alpha191] | yes |
| 0.909 | seed_a158_roc30.py [alpha158] | seed_a191_018.py [alpha191] | yes |
| 0.909 | seed_a158_roc5.py [alpha158] | seed_a191_014.py [alpha191] | yes |
| 0.909 | seed_a158_roc60.py [alpha158] | seed_a191_018.py [alpha191] | yes |
| 0.909 | seed_a158_std5.py [alpha158] | seed_a191_018.py [alpha191] | yes |
| 0.906 | seed_a101_032.py [alpha101] | seed_a191_026.py [alpha191] | yes |
| 0.905 | seed_a158_beta20.py [alpha158] | seed_a191_116.py [alpha191] | yes |
| 0.900 | seed_a158_klow2.py [alpha158] | seed_a101_101.py [alpha101] | yes |
| 0.900 | seed_a158_kup2.py [alpha158] | seed_a101_101.py [alpha101] | yes |
| 0.900 | seed_a158_rank20.py [alpha158] | seed_a191_116.py [alpha191] | yes |
