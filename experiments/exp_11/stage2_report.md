# Stage 2 report: exp_11

- **GATE REGIME: RESEARCH_RELAXED — exploration thresholds, NOT the report-literal gates** (t>=1.0 + FDR q<=0.25 [relaxed], DSR>=0.1, IC-stability, autocorr>=0.7, fit-calmar>0.0 [deviation #10], stab9y>=0.6 [strict-only gate]; ADF diagnostic-only)
- book: long_short; selection span: V1 2022-01-03..2023-12-29 (V2 2023 reserved for the combiner race)
- candidates: 42; archive trials: 1238; corr-clusters (DSR n): 30; participation ratio: 9.4; criterion: rank_icir
- pool PBO (CSCV, 30 cluster medoids): 0.185 (pass < 0.5); full-matrix: 0.212
- mode: soft; admitted: 6

| id | leak | t_NW(v1) | fit_cal | stab | stab9y | DSR(v1) | autocorr | style | rank_icir(v1) | admissible |
|----|------|----------|---------|------|--------|---------|----------|-------|------------|------------|
| 8d0e812d | LEAK | +4.22 | +0.47 | ok | 1.00 | 0.21 | 0.997 | - | +0.206 | no |
| f343ffbc | ok | +4.18 | -0.21 FAIL | ok | 0.62 | 0.08 | 0.994 | volatility | +0.196 | no |
| fab5aa03 | LEAK | +4.08 | +0.08 | ok | 0.75 | 0.03 | 0.997 | - | +0.192 | no |
| 5bede1e5 | LEAK | +3.62 | +0.80 | ok | 1.00 | 0.18 | 0.999 | momentum | +0.181 | no |
| febdf85b | ok | +3.57 | +0.17 | ok | 0.75 | 0.17 | 0.996 | - | +0.180 | YES |
| e5b61ebc | ok | +3.55 | +0.65 | ok | 0.86 | 0.87 | 0.993 | - | +0.167 | YES |
| f5b0c5c6 | LEAK | +3.37 | +0.09 | ok | 1.00 | 0.02 | 0.999 | - | +0.155 | no |
| d3ff10d8 | ok | +3.31 | +0.04 | ok | 0.75 | 0.17 | 0.952 | - | +0.167 | YES |
| 43d13476 | LEAK | +3.03 | +0.36 | ok | 1.00 | 0.13 | 0.999 | momentum | +0.150 | no |
| 175de0c6 | LEAK | +2.98 | +0.66 | ok | 1.00 | 0.88 | 0.997 | - | +0.154 | no |
| 9db27742 | LEAK | +2.96 | +0.22 | ok | 0.88 | 0.08 | 0.997 | - | +0.140 | no |
| 6d894033 | LEAK | +2.95 | +0.53 | ok | 1.00 | 0.19 | 0.998 | - | +0.145 | no |
| b1e0ac31 | LEAK | +2.94 | -0.01 FAIL | ok | 0.75! | 0.27 | 0.998 | - | +0.139 | no |
| 2d684042 | LEAK | +2.94 | +0.51 | ok | 0.86 | 0.13 | 0.997 | - | +0.140 | no |
| e0244257 | LEAK | +2.81 | +0.45 | ok | 0.88 | 0.46 | 0.998 | - | +0.141 | no |
| 225265fc | LEAK | +2.49 | +0.16 | ok | 0.88 | 0.10 | 0.996 | - | +0.119 | no |
| 1e390d2e | ok | +2.41 | -0.06 FAIL | ok | 0.75 | 0.27 | 0.924 | - | +0.116 | no |
| cb71dbff | LEAK | +1.84 | +0.17 | ok | 0.88 | 0.20 | 0.997 | - | +0.104 | no |
| 6dc02586 | ok | +1.74 | +0.11 | ok | 1.00 | 0.13 | 1.000 | - | +0.073 | YES |
| 561bc147 | LEAK | +1.62 | +0.30 | ok | 0.88 | 0.58 | 0.998 | - | +0.078 | no |
| 2fe60304 | ok | +1.58 | +0.37 | ok | 0.88 | 0.43 | 0.934 | reversal | +0.076 | YES |
| ee92bbb7 | ok | +1.50 | +0.41 | ok | 0.62 | 0.38 | 0.997 | - | +0.079 | YES |
| d97d6c15 | ok | +1.49 | +0.42 | no | 0.62! | 0.10 | 0.996 | - | +0.078 | no |
| 9594c503 | LEAK | +1.23 | +0.03 | ok | 0.75 | 0.39 | 0.998 | - | +0.053 | no |
| f0871966 | LEAK | +1.18 | +0.48 | ok | 1.00 | 0.28 | 0.998 | - | +0.055 | no |
| 64813574 | LEAK | +0.74 | +0.88 | no | 0.75 | 0.25 | 0.999 | - | +0.034 | no |
| 72f3166d | ok | +0.49 | +0.28 | no | 0.57! | 0.07 | 0.995 | - | +0.023 | no |
| e9a57ed1 | LEAK | +0.31 | +0.49 | no | 0.71 | 0.40 | 0.998 | - | +0.016 | no |
| 633e1192 | ok | -0.37 | +0.18 | no | 0.50! | 0.18 | 0.958 | - | -0.017 | no |
| 870bd9b1 | LEAK | -0.40 | +0.68 | ok | 0.57! | 0.97 | 0.998 | - | -0.018 | no |
| 4a78bcd4 | LEAK | -0.44 | +1.11 | ok | 0.50! | 0.78 | 0.997 | liquidity | -0.022 | no |
| 0d7172e5 | ok | -0.53 | -0.01 FAIL | no | 0.62 | 0.01 | 0.935 | - | -0.025 | no |
| 9e84c751 | ok | -0.66 | -0.06 FAIL | no | 0.38! | 0.09 | 0.997 | - | -0.030 | no |
| 7ff4c9ea | ok | -0.72 | +0.22 | no | 0.75 | 0.27 | 0.999 | - | -0.034 | no |
| 0a5f745f | ok | -0.90 | +0.48 | ok | 0.38! | 0.57 | 0.997 | liquidity | -0.042 | no |
| 14f9dc13 | LEAK | -1.12 | +1.16 | ok | 0.38! | 0.36 | 0.998 | liquidity | -0.054 | no |
| ebcfccf7 | LEAK | -1.17 | +0.85 | ok | 0.62! | 0.22 | 0.998 | liquidity | -0.061 | no |
| 2f22d69f | ok | -1.35 | +0.03 | no | 0.25! | 0.00 | 0.726 | - | -0.066 | no |
| 1dceca8e | ok | -2.00 | +0.00 | ok | 0.88 | 0.00 | 0.936 | - | -0.091 | no |
| 6780a3b0 | LEAK | -2.48 | +0.50 | ok | 0.71 | 0.02 | 0.997 | liquidity | -0.122 | no |
| 6fecc1a6 | ok | -3.03 | -0.13 FAIL | ok | 0.88 | 0.00 | 0.939 | reversal | -0.154 | no |
| 6043d279 | LEAK | -3.37 | +0.49 | ok | 0.50! | 0.17 | 0.998 | liquidity,size | -0.165 | no |
