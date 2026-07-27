# Stage 2 report: exp_16

- **GATE REGIME: RESEARCH_RELAXED — exploration thresholds, NOT the report-literal gates** (t>=2.0 + FDR q<=0.1 [relaxed], DSR>=0.5, IC-stability, autocorr>=0.7, fit-calmar>0.0 [deviation #10], stab9y>=0.6 [hard: paper_strict/wf_relaxed]; ADF diagnostic-only)
- block-consistency (Task 5, wf_relaxed only): block_pos_frac>=0.55 AND worst_block_mdd<=0.35
- book: long; selection span: V1 2022-01-03..2022-12-30 (V2 2023 reserved for the combiner race)
- candidates: 77; archive trials: 1328; corr-clusters (DSR n): 18; participation ratio: 2.4; criterion: calmar
- pool PBO (CSCV, 18 cluster medoids): 0.006 (pass < 0.5); full-matrix: 0.008
- mode: soft; admitted: 4

| id | leak | t_NW(v1) | fit_cal | stab | stab9y | DSR(v1) | autocorr | style | calmar(v1) | admissible |
|----|------|----------|---------|------|--------|---------|----------|-------|------------|------------|
| b8f38d9f | ok | +2.83 | +1.46 | ok | 0.78 | 0.60 | 0.980 | - | +0.094 | YES |
| 9198e191 | ok | +2.57 | +2.10 | ok | 0.78 | 0.75 | 0.991 | - | -0.463 | no |
| c44fe834 | ok | +2.54 | +2.22 | ok | 0.67 | 0.74 | 0.947 | reversal | -0.486 | YES |
| 3b6aaf1c | ok | +2.53 | +2.40 | ok | 0.78 | 0.44 | 0.903 | reversal | -0.662 | no |
| 69713bbc | ok | +2.50 | +2.19 | no | 0.78 | 0.90 | 0.990 | momentum | -0.580 | no |
| f64a0daf | ok | +2.46 | +1.96 | ok | 0.89 | 0.26 | 0.942 | - | -0.802 | no |
| e2a83893 | ok | +2.39 | +1.84 | ok | 0.89 | 0.70 | 0.839 | reversal | -0.369 | YES |
| 00f05f38 | ok | +2.37 | +1.33 | ok | 0.78 | 0.75 | 0.963 | reversal | -0.440 | no |
| 1463ef0f | ok | +2.29 | +0.89 | ok | 0.56! | 0.46 | 0.999 | liquidity | -0.770 | no |
| 14fd9e1c | ok | +2.24 | +1.72 | ok | 0.78 | 0.60 | 0.999 | liquidity | -0.692 | no |
| 536aee47 | ok | +2.20 | +2.10 | ok | 0.89 | 0.70 | 0.923 | reversal | -0.525 | YES |
| 63d65f68 | ok | +2.14 | +2.16 | ok | 0.78 | 0.38 | 1.000 | - | -0.734 | no |
| bc979656 | ok | +2.10 | +1.71 | ok | 0.78 | 0.30 | 0.918 | - | -0.705 | no |
| 8176d0b9 | ok | +2.04 | +1.54 | ok | 0.78 | 0.57 | 0.954 | - | -0.645 | no |
| 3c2aff8f | ok | +2.04 | +1.81 | ok | 0.78 | 0.47 | 0.995 | - | -0.641 | no |
| bb37b672 | ok | +2.02 | +1.72 | ok | 0.78 | 0.22 | 0.993 | - | -0.766 | no |
| a6e04f1d | ok | +1.98 | +1.25 | ok | 0.44! | 0.40 | 1.000 | liquidity | -0.709 | no |
| 2f945e5a | LEAK | +1.85 | +1.61 | ok | 0.56! | 0.77 | 0.990 | - | -0.431 | no |
| c6a6d83f | ok | +1.76 | +1.21 | ok | 0.67 | 0.10 | 0.947 | - | -0.777 | no |
| 0d8b6619 | ok | +1.73 | +1.73 | ok | 0.78 | 0.62 | 0.961 | reversal | -0.522 | no |
| f2f3e501 | ok | +1.72 | +1.44 | ok | 0.78 | 0.49 | 0.930 | - | -0.708 | no |
| a22e3750 | ok | +1.64 | +1.91 | ok | 0.67! | 0.45 | 1.000 | - | -0.729 | no |
| 1ed513a2 | ok | +1.42 | +1.73 | ok | 0.78 | 0.20 | 0.929 | - | -0.771 | no |
| da5ac8d4 | ok | +1.31 | +1.69 | ok | 0.78 | 0.24 | 0.999 | - | -0.776 | no |
| 0f3404d6 | ok | +1.23 | +1.76 | ok | 0.89 | 0.67 | 0.997 | - | -0.436 | no |
| f8a81d74 | ok | +1.13 | +1.52 | ok | 0.67 | 0.05 | 0.775 | - | -0.809 | no |
| fca7fa3f | ok | +0.98 | +1.59 | ok | 0.89 | 0.33 | 0.995 | - | -0.674 | no |
| e99c105b | ok | +0.95 | +1.72 | ok | 0.78 | 0.47 | 0.967 | reversal | -0.701 | no |
| 08ac93e1 | ok | +0.92 | +2.48 | no | 0.78 | 0.82 | 0.988 | - | -0.280 | no |
| 55c49e9d | ok | +0.62 | +1.14 | ok | 0.56! | 0.72 | 0.989 | - | -0.565 | no |
| b7ae6297 | ok | +0.39 | +1.81 | ok | 0.67 | 0.40 | 1.000 | - | -0.726 | no |
| 092b7241 | ok | +0.27 | +1.63 | ok | 0.67! | 0.56 | 0.998 | - | -0.697 | no |
| a5e2373f | ok | +0.19 | +2.87 | no | 0.78 | 0.51 | 0.967 | - | -0.727 | no |
| 260599b1 | LEAK | +0.13 | +2.82 | ok | 0.78 | 0.65 | 0.983 | - | -0.612 | no |
| 45519d44 | ok | +0.04 | +1.57 | ok | 0.56! | 0.07 | 0.913 | - | -0.804 | no |
| 9515c3be | ok | +0.00 | +2.66 | no | 0.78 | 1.00 | 0.998 | momentum | +4.177 | no |
| 7288da12 | ok | -0.04 | +2.50 | no | 0.44! | 0.21 | 0.974 | - | -0.775 | no |
| c2caa868 | ok | -0.19 | +2.01 | no | 0.33! | 0.28 | 0.977 | - | -0.734 | no |
| dd3a658f | ok | -0.20 | +2.23 | no | 0.33! | 0.22 | 0.976 | - | -0.729 | no |
| 7578ab2f | ok | -0.33 | +1.68 | ok | 0.44! | 0.45 | 0.960 | - | -0.707 | no |
| 0ca03c91 | LEAK | -0.42 | +2.67 | no | 0.33! | 0.14 | 0.975 | - | -0.804 | no |
| 8ab382be | ok | -0.42 | +1.95 | no | 0.44! | 0.80 | 0.980 | - | -0.231 | no |
| 09b15fd8 | ok | -0.44 | +1.35 | no | 0.22! | 0.35 | 0.954 | - | -0.750 | no |
| 3b32b316 | LEAK | -0.46 | +2.80 | no | 0.33! | 0.15 | 0.975 | - | -0.774 | no |
| 12f674de | ok | -0.57 | +2.02 | ok | 0.67! | 0.59 | 0.992 | - | -0.504 | no |
| 43ffff76 | ok | -0.64 | +1.66 | ok | 0.56! | 0.53 | 0.996 | - | -0.690 | no |
| 0f5de1f8 | LEAK | -0.70 | +2.53 | no | 0.44! | 0.23 | 0.984 | - | -0.772 | no |
| b809b61a | ok | -0.78 | +2.08 | ok | 0.33! | 0.42 | 0.994 | - | -0.701 | no |
| 36d9dbb1 | ok | -0.88 | +1.90 | ok | 0.22! | 0.22 | 0.392 | - | -0.759 | no |
| 9aca24f0 | ok | -0.92 | +1.59 | no | 0.44! | 0.30 | 0.984 | - | -0.686 | no |
| 59536183 | ok | -0.95 | +1.46 | ok | 0.67 | 0.25 | 0.909 | - | -0.728 | no |
| 205632d6 | ok | -1.25 | +0.83 | ok | 0.56! | 0.35 | 0.950 | reversal | -0.689 | no |
| 086fae62 | ok | -1.35 | +0.89 | ok | 0.56! | 0.24 | 0.912 | reversal | -0.761 | no |
| ce505bd1 | ok | -1.52 | +1.61 | ok | 0.56! | 0.40 | 0.985 | volatility | +0.219 | no |
| 2cc8e6ba | ok | -1.81 | +1.74 | ok | 0.56! | 0.25 | 0.983 | - | -0.755 | no |
| a78a0296 | ok | -1.86 | +1.50 | ok | 0.67 | 0.33 | 0.985 | - | -0.761 | no |
| f22fcde1 | ok | -1.91 | +1.50 | ok | 0.67 | 0.30 | 0.984 | - | -0.724 | no |
| af877b6f | ok | -2.10 | +0.85 | ok | 0.56! | 0.09 | 0.879 | reversal | -0.789 | no |
| a4e28841 | ok | -2.14 | +1.89 | ok | 0.22! | 0.32 | 0.623 | - | -0.765 | no |
| a2682dad | ok | -2.27 | +1.29 | ok | 0.67 | 0.31 | 0.917 | - | -0.750 | no |
| 030273c5 | ok | -3.36 | +1.26 | ok | 0.78 | 0.00 | 0.438 | - | -0.852 | no |
| 2341d35a | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| f5736b83 | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| a2b5091d | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| 225d51fc | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| 1f967ed3 | ERR | ImportError: cannot import name 'RSQUARE_T' from 'helper' (/ | | | | | | | | no |
| 26d50bda | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| 84e767b0 | ERR | ImportError: cannot import name 'RSQUARE_T' from 'helper' (/ | | | | | | | | no |
| 456773f0 | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| b9260c7a | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| 5b5ad2cd | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| e5be55e1 | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| b88d8eda | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| f78a49a4 | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| d5384515 | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| 0aa7d931 | ERR | ImportError: cannot import name 'SLOPE_T' from 'helper' (/ho | | | | | | | | no |
| 2e4eda50 | ERR | ImportError: cannot import name 'RSQUARE_T' from 'helper' (/ | | | | | | | | no |
