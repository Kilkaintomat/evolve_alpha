# Библиотека exp_12: лучшая комбинация факторов

Комбайнер: ic_blend_rolling (книга long_short).
Скор бумаги: S_it = sum_k w_kt z_kit / sum_k |w_kt|, где z — z-оценка фактора в срезе дня (обрезка медиана±3MAD), w_kt — скользящий ICIR фактора за 250 дней (минимум 125), сдвинутый на 2 дня.

Состав (статический ICIR на окне отбора — стартовое приближение веса):

- `46341828` (поколение 12, сид-предок seed_50_consistency): вес~+0.113; fitness +6.02; код strategy_46341828.py; происхождение lineage_46341828.md
- `4b4bf476` (поколение 6, сид-предок seed_60_alpha006_slow): вес~+0.126; fitness +5.91; код strategy_4b4bf476.py; происхождение lineage_4b4bf476.md
- `7ba3b9d9` (поколение 4, сид-предок seed_33_trend_quality): вес~+0.092; fitness +6.06; код strategy_7ba3b9d9.py; происхождение lineage_7ba3b9d9.md
- `750a5160` (поколение 4, сид-предок seed_52_trend_multi_ma): вес~+0.128; fitness +4.84; код strategy_750a5160.py; происхождение lineage_750a5160.md
- `e47ff63c` (поколение 1, сид-предок seed_4_resid_mom): вес~+0.096; fitness +4.61; код strategy_e47ff63c.py; происхождение lineage_e47ff63c.md
- `e2d19a68` (поколение 3, сид-предок seed_52_trend_multi_ma): вес~+0.098; fitness +5.24; код strategy_e2d19a68.py; происхождение lineage_e2d19a68.md
- `12873907` (поколение 9, сид-предок seed_50_consistency): вес~+0.089; fitness +7.46; код strategy_12873907.py; происхождение lineage_12873907.md
- `c3c79a40` (поколение 1, сид-предок seed_29_obv_slope): вес~+0.076; fitness +4.35; код strategy_c3c79a40.py; происхождение lineage_c3c79a40.md
- `4d617d35` (поколение 1, сид-предок seed_52_trend_multi_ma): вес~+0.156; fitness +2.02; код strategy_4d617d35.py; происхождение lineage_4d617d35.md
- `ce46092f` (поколение 4, сид-предок seed_29_obv_slope): вес~+0.103; fitness +4.45; код strategy_ce46092f.py; происхождение lineage_ce46092f.md

Применение: scripts/run_stage3.py строит смесь и карточки; scripts/dump_factor_series.py даёт серию одного фактора.
Полные карточки смеси: ../research_metrics.json (2014–2023) и ../test_metrics.json (2024+).