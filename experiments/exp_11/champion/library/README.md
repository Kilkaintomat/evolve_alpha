# Библиотека exp_11: лучшая комбинация факторов

Комбайнер: ic_blend_rolling (книга long_short).
Скор бумаги: S_it = sum_k w_kt z_kit / sum_k |w_kt|, где z — z-оценка фактора в срезе дня (обрезка медиана±3MAD), w_kt — скользящий ICIR фактора за 250 дней (минимум 125), сдвинутый на 2 дня.

Состав (статический ICIR на окне отбора — стартовое приближение веса):

- `febdf85b` (поколение 1, сид-предок seed_33_trend_quality): вес~+0.180; fitness +1.82; код strategy_febdf85b.py; происхождение lineage_febdf85b.md
- `e5b61ebc` (поколение 11, сид-предок seed_6_high_52w): вес~+0.167; fitness +1.90; код strategy_e5b61ebc.py; происхождение lineage_e5b61ebc.md
- `d3ff10d8` (поколение 1, сид-предок seed_30_clv_cmf): вес~+0.167; fitness +0.55; код strategy_d3ff10d8.py; происхождение lineage_d3ff10d8.md
- `ee92bbb7` (поколение 5, сид-предок seed_48_rate_beta_cond): вес~+0.079; fitness +3.21; код strategy_ee92bbb7.py; происхождение lineage_ee92bbb7.md
- `2fe60304` (поколение 1, сид-предок seed_29_obv_slope): вес~+0.076; fitness +1.09; код strategy_2fe60304.py; происхождение lineage_2fe60304.md
- `6dc02586` (поколение 2, сид-предок seed_6_high_52w): вес~+0.073; fitness +2.65; код strategy_6dc02586.py; происхождение lineage_6dc02586.md

Применение: scripts/run_stage3.py строит смесь и карточки; scripts/dump_factor_series.py даёт серию одного фактора.
Полные карточки смеси: ../research_metrics.json (2014–2023) и ../test_metrics.json (2024+).