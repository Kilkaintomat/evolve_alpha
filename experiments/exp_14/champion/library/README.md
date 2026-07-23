# Библиотека exp_14: лучшая комбинация факторов

Комбайнер: ic_blend_rolling (книга long_only).
Скор бумаги: S_it = sum_k w_kt z_kit / sum_k |w_kt|, где z — z-оценка фактора в срезе дня (обрезка медиана±3MAD), w_kt — скользящий ICIR фактора за 250 дней (минимум 125), сдвинутый на 2 дня.

Состав (статический ICIR на окне отбора — стартовое приближение веса):

- `529de675` (поколение 4, сид-предок seed_29_obv_slope): вес~+0.096; fitness +5.55; код strategy_529de675.py; происхождение lineage_529de675.md
- `f0aa74d3` (поколение 1, сид-предок seed_16_turnover): вес~+0.100; fitness +2.82; код strategy_f0aa74d3.py; происхождение lineage_f0aa74d3.md
- `e90d3357` (поколение 6, сид-предок seed_14_bab): вес~+0.128; fitness +5.59; код strategy_e90d3357.py; происхождение lineage_e90d3357.md
- `8bdce467` (поколение 1, сид-предок seed_54_shallow_mdd): вес~+0.096; fitness +8.14; код strategy_8bdce467.py; происхождение lineage_8bdce467.md
- `65586d78` (поколение 1, сид-предок seed_52_trend_multi_ma): вес~+0.143; fitness +3.30; код strategy_65586d78.py; происхождение lineage_65586d78.md
- `98dcd244` (поколение 4, сид-предок seed_22_price_ma): вес~+0.203; fitness +4.85; код strategy_98dcd244.py; происхождение lineage_98dcd244.md
- `de88e313` (поколение 6, сид-предок seed_59_attention_slow): вес~+0.205; fitness +4.12; код strategy_de88e313.py; происхождение lineage_de88e313.md
- `70fc2111` (поколение 2, сид-предок seed_22_price_ma): вес~+0.195; fitness +3.24; код strategy_70fc2111.py; происхождение lineage_70fc2111.md
- `0968255e` (поколение 1, сид-предок seed_32_rsv_channel): вес~+0.228; fitness +1.03; код strategy_0968255e.py; происхождение lineage_0968255e.md
- `85944c56` (поколение 2, сид-предок seed_14_bab): вес~+0.098; fitness +6.10; код strategy_85944c56.py; происхождение lineage_85944c56.md
- `e5c7be70` (поколение 2, сид-предок seed_34_vol_of_vol): вес~+0.102; fitness +7.02; код strategy_e5c7be70.py; происхождение lineage_e5c7be70.md
- `70d6a35b` (поколение 4, сид-предок seed_14_bab): вес~+0.214; fitness +5.07; код strategy_70d6a35b.py; происхождение lineage_70d6a35b.md
- `5450b64b` (поколение 1, сид-предок seed_45_vol_term): вес~+0.083; fitness +3.40; код strategy_5450b64b.py; происхождение lineage_5450b64b.md
- `9945a703` (поколение 4, сид-предок seed_14_bab): вес~+0.109; fitness +5.77; код strategy_9945a703.py; происхождение lineage_9945a703.md
- `e3dc9d1d` (поколение 1, сид-предок seed_23_alpha101): вес~+0.206; fitness +4.77; код strategy_e3dc9d1d.py; происхождение lineage_e3dc9d1d.md
- `f5173533` (поколение 2, сид-предок seed_22_price_ma): вес~+0.225; fitness +9.28; код strategy_f5173533.py; происхождение lineage_f5173533.md
- `185cabb4` (поколение 1, сид-предок seed_30_clv_cmf): вес~+0.173; fitness +0.61; код strategy_185cabb4.py; происхождение lineage_185cabb4.md
- `2d20868c` (поколение 1, сид-предок seed_49_close_vs_vwap): вес~+0.165; fitness +2.12; код strategy_2d20868c.py; происхождение lineage_2d20868c.md
- `9b5d1cbf` (поколение 1, сид-предок seed_20_idio_skew): вес~+0.066; fitness -0.68; код strategy_9b5d1cbf.py; происхождение lineage_9b5d1cbf.md
- `4523dd63` (поколение 1, сид-предок seed_19_max_daily): вес~+0.133; fitness +3.84; код strategy_4523dd63.py; происхождение lineage_4523dd63.md
- `b52547db` (поколение 3, сид-предок seed_29_obv_slope): вес~+0.184; fitness +7.42; код strategy_b52547db.py; происхождение lineage_b52547db.md
- `cd31bb57` (поколение 1, сид-предок seed_50_consistency): вес~+0.228; fitness +6.70; код strategy_cd31bb57.py; происхождение lineage_cd31bb57.md
- `e2ee49b8` (поколение 6, сид-предок seed_14_bab): вес~+0.103; fitness +5.94; код strategy_e2ee49b8.py; происхождение lineage_e2ee49b8.md
- `2e730bfb` (поколение 1, сид-предок seed_22_price_ma): вес~+0.177; fitness +6.23; код strategy_2e730bfb.py; происхождение lineage_2e730bfb.md
- `49b4178f` (поколение 6, сид-предок seed_14_bab): вес~+0.120; fitness +6.62; код strategy_49b4178f.py; происхождение lineage_49b4178f.md
- `e92b8642` (поколение 3, сид-предок seed_59_attention_slow): вес~+0.164; fitness +5.79; код strategy_e92b8642.py; происхождение lineage_e92b8642.md
- `a853e733` (поколение 2, сид-предок seed_14_bab): вес~+0.196; fitness +7.51; код strategy_a853e733.py; происхождение lineage_a853e733.md
- `7b8dcb47` (поколение 1, сид-предок seed_5_trend_ownret): вес~+0.192; fitness +9.25; код strategy_7b8dcb47.py; происхождение lineage_7b8dcb47.md
- `91528bd4` (поколение 6, сид-предок seed_14_bab): вес~+0.094; fitness +7.57; код strategy_91528bd4.py; происхождение lineage_91528bd4.md
- `c31eb15f` (поколение 1, сид-предок seed_26_fip_mom): вес~+0.116; fitness +2.48; код strategy_c31eb15f.py; происхождение lineage_c31eb15f.md
- `1f96fab2` (поколение 7, сид-предок seed_14_bab): вес~+0.175; fitness +6.89; код strategy_1f96fab2.py; происхождение lineage_1f96fab2.md

Применение: scripts/run_stage3.py строит смесь и карточки; scripts/dump_factor_series.py даёт серию одного фактора.
Полные карточки смеси: ../research_metrics.json (2014–2023) и ../test_metrics.json (2024+).