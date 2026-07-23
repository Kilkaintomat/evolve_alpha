# Библиотека exp_13: лучшая комбинация факторов

Комбайнер: ic_blend_rolling (книга long_short).
Скор бумаги: S_it = sum_k w_kt z_kit / sum_k |w_kt|, где z — z-оценка фактора в срезе дня (обрезка медиана±3MAD), w_kt — скользящий ICIR фактора за 250 дней (минимум 125), сдвинутый на 2 дня.

Состав (статический ICIR на окне отбора — стартовое приближение веса):

- `7ecbabdd` (поколение 1, сид-предок seed_5_trend_ownret): вес~+0.192; fitness +4.45; код strategy_7ecbabdd.py; происхождение lineage_7ecbabdd.md
- `572c04a5` (поколение 2, сид-предок seed_16_turnover): вес~+0.200; fitness +4.98; код strategy_572c04a5.py; происхождение lineage_572c04a5.md
- `62585b03` (поколение 1, сид-предок seed_4_resid_mom): вес~+0.100; fitness +4.61; код strategy_62585b03.py; происхождение lineage_62585b03.md
- `7ba213fe` (поколение 1, сид-предок seed_29_obv_slope): вес~+0.074; fitness +4.35; код strategy_7ba213fe.py; происхождение lineage_7ba213fe.md
- `fb2b34c9` (поколение 2, сид-предок seed_29_obv_slope): вес~+0.078; fitness +4.81; код strategy_fb2b34c9.py; происхождение lineage_fb2b34c9.md
- `bdce013d` (поколение 1, сид-предок seed_6_high_52w): вес~+0.214; fitness +3.81; код strategy_bdce013d.py; происхождение lineage_bdce013d.md
- `45d201ff` (поколение 2, сид-предок seed_50_consistency): вес~+0.245; fitness +5.05; код strategy_45d201ff.py; происхождение lineage_45d201ff.md
- `39bca9c3` (поколение 5, сид-предок seed_22_price_ma): вес~+0.186; fitness +5.58; код strategy_39bca9c3.py; происхождение lineage_39bca9c3.md
- `0f41ba13` (поколение 1, сид-предок seed_22_price_ma): вес~+0.177; fitness +2.53; код strategy_0f41ba13.py; происхождение lineage_0f41ba13.md
- `41568204` (поколение 1, сид-предок seed_57_vwap_press_slow): вес~+0.253; fitness +0.50; код strategy_41568204.py; происхождение lineage_41568204.md

Применение: scripts/run_stage3.py строит смесь и карточки; scripts/dump_factor_series.py даёт серию одного фактора.
Полные карточки смеси: ../research_metrics.json (2014–2023) и ../test_metrics.json (2024+).