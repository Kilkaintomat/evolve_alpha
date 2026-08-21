# exp31_score_smoothing: EMA-сглаживание скорингов wf-рук, книга B2 k=3/n_drop=2

Предрегистрация: `docs/protocol/exp31_score_smoothing.md` (заморожена до прогонов). Скоринги четырёх wf-рук взяты из `exp30_extended_rankers` без пересчёта моделей; сглаживание — EMA по прошлым барам (Gârleanu–Pedersen, trading rate α = 2/(span+1)), применённая к полной OOS-матрице до нарезки окон. Span выбран правилом выравнивания оборота с якорем `equal_rank_fit` на окне fit — без единой метрики результата.

**Статус окон 2025+.** Отложенная выборка exp_22 вскрыта раньше; окна w202501 / w202601 / w202603 — ретроспективное расширение уже открытых данных, а не новый холдаут. Ни одно решение о span по ним не принималось.

**Статус результата — описательный.** Боевой комбайнер остаётся `equal_rank` при любом исходе (решение П-21); `scripts/run_stage3.py` не меняется.

## Выбранные span (правило 6.1: оборот не выше якоря на fit)

| набор | рука | реализация | цель | S* | α | цель достигнута | лестница монотонна | оборот fit до | после | до/после w202501 |
|---|---|---|---|---|---|---|---|---|---|---|
| base | equal_rank_wf | ema_raw | 158.4 | 2 | 0.667 | да | да | 165.6 | 122.1 | 133.1 → 94.6 (71%) |
| base | equal_rank_wf | ema_rank | 158.4 | 2 | 0.667 | да | НЕТ (перебор 6.1) | 165.6 | 139.4 | 133.1 → 108.2 (81%) |
| base | ic_blend_wf | ema_raw | 158.4 | 2 | 0.667 | да | да | 169.6 | 126.6 | 124.1 → 94.1 (76%) |
| base | ic_blend_wf | ema_rank | 158.4 | 2 | 0.667 | да | НЕТ (перебор 6.1) | 169.6 | 144.5 | 124.1 → 103.9 (84%) |
| base | catboost_yetirank_wf | ema_raw | 158.4 | 7 | 0.250 | да | НЕТ (перебор 6.1) | 313.5 | 151.7 | 289.6 → 126.6 (44%) |
| base | catboost_yetirank_wf | ema_rank | 158.4 | 7 | 0.250 | да | да | 313.5 | 156.7 | 289.6 → 134.6 (46%) |
| base | dual_catboost_yetirank_wf | ema_raw | 158.4 | 7 | 0.250 | да | да | 311.9 | 148.4 | 304.6 → 148.3 (49%) |
| base | dual_catboost_yetirank_wf | ema_rank | 158.4 | 7 | 0.250 | да | НЕТ (перебор 6.1) | 312.0 | 157.5 | 304.5 → 150.5 (49%) |
| strong | equal_rank_wf | ema_raw | 140.6 | 2 | 0.667 | да | да | 144.2 | 107.4 | 118.4 → 89.8 (76%) |
| strong | equal_rank_wf | ema_rank | 140.6 | 2 | 0.667 | да | НЕТ (перебор 6.1) | 144.2 | 125.1 | 118.4 → 100.2 (85%) |
| strong | ic_blend_wf | ema_raw | 140.6 | 2 | 0.667 | да | НЕТ (перебор 6.1) | 143.8 | 108.9 | 100.8 → 80.2 (80%) |
| strong | ic_blend_wf | ema_rank | 140.6 | 2 | 0.667 | да | да | 143.8 | 125.2 | 100.8 → 90.6 (90%) |
| strong | catboost_yetirank_wf | ema_raw | 140.6 | 7 | 0.250 | да | да | 282.8 | 133.9 | 264.5 → 119.0 (45%) |
| strong | catboost_yetirank_wf | ema_rank | 140.6 | 7 | 0.250 | да | да | 282.8 | 138.2 | 264.5 → 124.0 (47%) |
| strong | dual_catboost_yetirank_wf | ema_raw | 140.6 | 7 | 0.250 | да | НЕТ (перебор 6.1) | 288.6 | 134.7 | 297.1 → 127.2 (43%) |
| strong | dual_catboost_yetirank_wf | ema_rank | 140.6 | 7 | 0.250 | да | да | 288.6 | 136.5 | 296.8 → 133.8 (45%) |

**Нарушение невозрастания оборота по лестнице.** Для перечисленных пар S* выбран объявленным запасным путём раздела 6.1 (полный целочисленный перебор, то же правило «наименьший span с оборотом не выше цели»); последовательности проб — в `span_selection.csv`:

- base/equal_rank_wf/ema_rank: рост на 233→250 (12.32→12.56), выбран span=2
- base/ic_blend_wf/ema_rank: рост на 233→250 (14.99→15.13), выбран span=2
- base/catboost_yetirank_wf/ema_raw: рост на 233→250 (18.18→18.48), выбран span=7
- base/dual_catboost_yetirank_wf/ema_rank: рост на 233→250 (24.65→24.83), выбран span=7
- strong/equal_rank_wf/ema_rank: рост на 233→250 (13.77→14.03), выбран span=2
- strong/ic_blend_wf/ema_raw: рост на 233→250 (13.37→13.64), выбран span=2
- strong/dual_catboost_yetirank_wf/ema_raw: рост на 233→250 (21.24→21.43), выбран span=7

## Находка теста 1: паритет span=1 с exp30

Контроли `@span1` сверены с картами `exp30_extended_rankers` побитово (обе реализации, все руки, все окна).
Расхождения (все остальные пары совпали побитово):

| набор | рука | реализация | окно | дней разошлось | из | первый день |
|---|---|---|---|---|---|---|
| base | dual_catboost_yetirank_wf | ema_rank | fit | 12 | 2249 | 2015-08-27 |
| base | dual_catboost_yetirank_wf | ema_rank | val | 9 | 510 | 2023-03-24 |
| base | dual_catboost_yetirank_wf | ema_rank | w202501 | 2 | 400 | 2025-05-14 |
| strong | dual_catboost_yetirank_wf | ema_rank | fit | 5 | 2249 | 2014-09-02 |
| strong | dual_catboost_yetirank_wf | ema_rank | w202501 | 4 | 400 | 2025-08-27 |

**Механизм** (`dual_rank.py`, `select_disjoint_sleeves`): конфликт голов — имя одновременно в top-k длинной и короткой — разрешается глобальным слиянием по паре (confidence, strength). confidence — внутриголовная позиция, инвариант к монотонному преобразованию скора; strength — робастный z сырых ЗНАЧЕНИЙ скора, к перцентильному рангу НЕ инвариантен. На барах, где конфликтное имя занимает одинаковую позицию в обеих головах, ничья по confidence рвётся через strength, и после ранг-преобразования — иначе: состав книги флипается, дальше расхождение тянется гистерезисом удержания. Поэтому каноническим контролем `@span1` (раздел 4 протокола: «обязан побитово совпасть с exp30») служит книга сырого скора (`ema_raw_s001`); книга `ema_rank_s001` посчитана и лежит в артефактах, её отличие от канона показано строкой `span1_parity_finding` в `paired_bootstrap.csv`.

## Обязательные оговорки протокола

**Сглаживание поднимает и необучаемые руки тоже** (раздел 2 протокола): `equal_rank_wf` и `ic_blend_wf` при сглаживании тоже растут, поэтому сокращение разрыва до якоря `equal_rank_fit` — отдельный вопрос, а не следствие подтверждённой гипотезы. Даже полное подтверждение правила успеха не означает, что обучаемая рука догнала якорь.

**Оборот зависит от дрейфа позиций** (раздел 6.2): `turnover_ann = mean(|tgt − cur|) × 252`, где `cur` — веса, снесённые реализованной доходностью с прошлого ребаланса. Правило выбора span поэтому «не использует ни одной метрики результата», а не «не видит доходностей вовсе»: дрейф действует одинаково на все руки и не может систематически подсказать, какая из них прибыльнее.

## Три контура издержек рядом

net — комиссия 3 бп; net_honest — плюс заём короткой ноги (2% годовых на короткий гросс, rebate) и 13% налог на дивиденды в шорте; net_ruonia — плюс RUONIA на свободные деньги. Оверлеи по исполненным весам, без повторной симуляции книги. У сглаженных рук честный контур наказывает слабее: заём пропорционален короткому гроссу и времени удержания, а не обороту.

### base, окно fit

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +80.0% | n/a | n/a | +0.49 | 42.4% | 158 | 2249 |
| catboost_yetirank_wf__ema_rank_s001 | control | -16.9% | -25.5% | +9.0% | -0.05 | 50.7% | 313 | 2249 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | -70.0% | -73.3% | -60.9% | -0.66 | 73.0% | 180 | 2249 |
| catboost_yetirank_wf__ema_rank_s007 | primary | -68.1% | -71.6% | -58.5% | -0.65 | 72.1% | 157 | 2249 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | -68.3% | -72.0% | -59.0% | -0.65 | 73.7% | 133 | 2249 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | -42.1% | -48.3% | -24.3% | -0.26 | 54.1% | 91 | 2249 |
| catboost_yetirank_wf__ema_raw_s001 | control | -16.9% | -25.5% | +9.0% | -0.05 | 50.7% | 313 | 2249 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | -26.0% | -33.6% | -2.9% | -0.08 | 51.5% | 176 | 2249 |
| catboost_yetirank_wf__ema_raw_s007 | primary | -40.2% | -47.1% | -22.7% | -0.19 | 59.9% | 152 | 2249 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | -47.7% | -53.6% | -32.3% | -0.25 | 65.3% | 125 | 2249 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | -74.4% | -77.3% | -66.8% | -0.59 | 82.3% | 78 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +3.5% | -7.6% | +35.1% | +0.11 | 49.4% | 312 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | -23.8% | -32.2% | -0.8% | -0.09 | 56.5% | 181 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | -38.4% | -45.4% | -20.1% | -0.22 | 55.9% | 157 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | -61.8% | -66.1% | -50.4% | -0.49 | 70.6% | 136 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +7.6% | -4.4% | +39.8% | +0.14 | 42.7% | 91 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +5.4% | -6.0% | +37.5% | +0.12 | 48.2% | 312 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | -5.9% | -15.9% | +23.0% | +0.06 | 57.6% | 177 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | -16.2% | -25.7% | +8.6% | -0.01 | 56.7% | 148 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | -31.9% | -39.7% | -11.8% | -0.13 | 58.1% | 124 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | -8.8% | -18.6% | +18.9% | +0.02 | 40.5% | 81 | 2249 |
| equal_rank_wf__ema_rank_s001 | control | +48.9% | +33.5% | +95.2% | +0.35 | 53.2% | 166 | 2249 |
| equal_rank_wf__ema_rank_s002 | primary | +33.3% | +19.6% | +74.9% | +0.28 | 55.5% | 139 | 2249 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +9.2% | -2.1% | +43.1% | +0.14 | 57.0% | 90 | 2249 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +54.3% | +38.5% | +102.5% | +0.37 | 46.3% | 65 | 2249 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +101.6% | +82.2% | +166.9% | +0.56 | 32.2% | 47 | 2249 |
| equal_rank_wf__ema_raw_s001 | control | +48.9% | +33.5% | +95.2% | +0.35 | 53.2% | 166 | 2249 |
| equal_rank_wf__ema_raw_s002 | primary | +26.2% | +13.6% | +66.1% | +0.24 | 55.8% | 122 | 2249 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +14.2% | +2.5% | +49.8% | +0.17 | 61.0% | 83 | 2249 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +68.4% | +50.7% | +120.5% | +0.43 | 51.9% | 60 | 2249 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +71.5% | +54.8% | +126.1% | +0.44 | 34.9% | 44 | 2249 |
| ic_blend_wf__ema_rank_s001 | control | +34.4% | +20.5% | +76.1% | +0.28 | 56.3% | 170 | 2249 |
| ic_blend_wf__ema_rank_s002 | primary | +34.0% | +20.5% | +76.2% | +0.28 | 54.1% | 144 | 2249 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +78.4% | +59.4% | +133.1% | +0.46 | 47.1% | 88 | 2249 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +104.9% | +83.3% | +167.7% | +0.56 | 41.0% | 66 | 2249 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +75.8% | +58.8% | +132.0% | +0.44 | 34.0% | 47 | 2249 |
| ic_blend_wf__ema_raw_s001 | control | +34.4% | +20.5% | +76.1% | +0.28 | 56.3% | 170 | 2249 |
| ic_blend_wf__ema_raw_s002 | primary | +9.4% | -1.7% | +43.7% | +0.14 | 62.4% | 127 | 2249 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +126.8% | +102.9% | +196.6% | +0.63 | 50.1% | 84 | 2249 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +74.7% | +56.1% | +128.3% | +0.44 | 46.8% | 62 | 2249 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +68.9% | +52.2% | +122.6% | +0.42 | 41.3% | 47 | 2249 |

### base, окно val

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +87.1% | n/a | n/a | +2.47 | 7.0% | 159 | 510 |
| catboost_yetirank_wf__ema_rank_s001 | control | +28.4% | +25.0% | +43.0% | +0.99 | 12.5% | 284 | 510 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | +46.1% | +41.3% | +61.7% | +1.57 | 12.8% | 168 | 510 |
| catboost_yetirank_wf__ema_rank_s007 | primary | +25.0% | +21.9% | +39.5% | +0.94 | 13.2% | 140 | 510 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +26.3% | +23.1% | +40.8% | +0.98 | 12.0% | 123 | 510 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +19.7% | +16.8% | +33.6% | +0.78 | 10.0% | 81 | 510 |
| catboost_yetirank_wf__ema_raw_s001 | control | +28.4% | +25.0% | +43.0% | +0.99 | 12.5% | 284 | 510 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +43.3% | +39.2% | +59.3% | +1.51 | 8.6% | 151 | 510 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +30.1% | +26.8% | +45.0% | +1.09 | 9.0% | 132 | 510 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +23.5% | +20.2% | +37.5% | +0.88 | 11.8% | 109 | 510 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +31.2% | +28.1% | +46.5% | +1.15 | 10.6% | 75 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | -12.4% | -14.5% | -2.1% | -0.40 | 19.9% | 297 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | +7.7% | +5.2% | +20.3% | +0.33 | 18.7% | 187 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +15.5% | +12.8% | +29.1% | +0.60 | 15.8% | 157 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +14.1% | +11.3% | +27.4% | +0.55 | 15.8% | 133 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +27.9% | +25.0% | +43.0% | +0.97 | 11.6% | 90 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | -13.9% | -15.9% | -3.7% | -0.46 | 20.9% | 297 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +0.7% | -1.5% | +12.8% | +0.10 | 16.4% | 178 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | -1.6% | -3.6% | +10.3% | +0.02 | 18.5% | 155 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | -1.1% | -3.1% | +10.8% | +0.03 | 20.1% | 121 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +14.4% | +11.8% | +28.0% | +0.56 | 12.9% | 79 | 510 |
| equal_rank_wf__ema_rank_s001 | control | +73.3% | +68.9% | +93.2% | +2.07 | 11.6% | 155 | 510 |
| equal_rank_wf__ema_rank_s002 | primary | +74.5% | +69.9% | +94.4% | +2.08 | 12.0% | 132 | 510 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +64.3% | +60.1% | +83.1% | +1.91 | 10.5% | 88 | 510 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +64.0% | +60.0% | +83.1% | +1.87 | 10.6% | 66 | 510 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +47.9% | +44.3% | +65.1% | +1.49 | 12.3% | 48 | 510 |
| equal_rank_wf__ema_raw_s001 | control | +73.3% | +68.9% | +93.2% | +2.07 | 11.6% | 155 | 510 |
| equal_rank_wf__ema_raw_s002 | primary | +85.8% | +80.9% | +107.0% | +2.29 | 11.4% | 119 | 510 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +53.3% | +49.1% | +70.5% | +1.65 | 10.5% | 84 | 510 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +69.0% | +64.9% | +88.7% | +2.03 | 11.1% | 58 | 510 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +62.1% | +58.1% | +80.8% | +1.89 | 9.9% | 48 | 510 |
| ic_blend_wf__ema_rank_s001 | control | +63.5% | +59.4% | +82.4% | +1.83 | 12.5% | 147 | 510 |
| ic_blend_wf__ema_rank_s002 | primary | +59.6% | +55.5% | +77.9% | +1.76 | 13.1% | 128 | 510 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +49.1% | +45.2% | +66.1% | +1.63 | 10.3% | 85 | 510 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +57.1% | +53.1% | +75.1% | +1.74 | 11.2% | 60 | 510 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +62.7% | +58.6% | +81.5% | +1.85 | 10.9% | 47 | 510 |
| ic_blend_wf__ema_raw_s001 | control | +63.5% | +59.4% | +82.4% | +1.83 | 12.5% | 147 | 510 |
| ic_blend_wf__ema_raw_s002 | primary | +68.9% | +64.3% | +88.0% | +2.00 | 10.7% | 108 | 510 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +67.7% | +63.4% | +87.0% | +2.03 | 10.5% | 74 | 510 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +61.4% | +57.5% | +80.2% | +1.84 | 9.8% | 57 | 510 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +54.8% | +50.9% | +72.7% | +1.66 | 9.9% | 45 | 510 |

### base, окно w2025only (ретроспективное расширение)

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| catboost_yetirank_wf__ema_rank_s001 | control | -7.9% | -8.8% | +0.2% | -0.69 | 14.1% | 294 | 254 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | +10.1% | +8.8% | +19.5% | +0.88 | 5.3% | 151 | 254 |
| catboost_yetirank_wf__ema_rank_s007 | primary | +5.2% | +3.8% | +14.0% | +0.50 | 7.8% | 137 | 254 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +19.8% | +18.5% | +30.1% | +1.65 | 7.2% | 113 | 254 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +27.4% | +26.0% | +38.4% | +2.14 | 3.9% | 79 | 254 |
| catboost_yetirank_wf__ema_raw_s001 | control | -7.9% | -8.8% | +0.2% | -0.69 | 14.1% | 294 | 254 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +28.1% | +26.7% | +39.2% | +2.13 | 4.0% | 160 | 254 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +30.4% | +29.1% | +41.8% | +2.45 | 6.2% | 127 | 254 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +28.3% | +26.9% | +39.3% | +2.17 | 4.6% | 110 | 254 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +34.6% | +33.3% | +46.4% | +2.75 | 4.3% | 69 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +15.7% | +14.4% | +25.6% | +1.34 | 10.5% | 301 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | +14.3% | +13.2% | +24.3% | +1.15 | 11.7% | 174 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +17.1% | +15.9% | +27.3% | +1.34 | 10.9% | 148 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +16.8% | +15.6% | +27.0% | +1.37 | 7.0% | 139 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +33.4% | +31.9% | +44.9% | +2.69 | 7.2% | 88 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +15.3% | +14.0% | +25.2% | +1.31 | 10.6% | 302 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +22.9% | +21.7% | +33.7% | +1.77 | 7.3% | 156 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +13.8% | +12.6% | +23.7% | +1.11 | 10.9% | 138 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +22.8% | +21.6% | +33.5% | +1.75 | 8.5% | 113 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +19.9% | +18.8% | +30.5% | +1.51 | 7.0% | 81 | 254 |
| equal_rank_wf__ema_rank_s001 | control | +16.3% | +14.7% | +26.0% | +1.32 | 11.0% | 135 | 254 |
| equal_rank_wf__ema_rank_s002 | primary | +15.8% | +14.1% | +25.3% | +1.27 | 11.6% | 107 | 254 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +22.3% | +20.7% | +32.6% | +1.65 | 11.3% | 73 | 254 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +18.0% | +16.5% | +28.1% | +1.32 | 11.9% | 57 | 254 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +12.4% | +10.9% | +21.9% | +0.89 | 11.0% | 40 | 254 |
| equal_rank_wf__ema_raw_s001 | control | +16.3% | +14.7% | +26.0% | +1.32 | 11.0% | 135 | 254 |
| equal_rank_wf__ema_raw_s002 | primary | +11.6% | +9.9% | +20.8% | +0.94 | 11.0% | 94 | 254 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +16.1% | +14.5% | +25.8% | +1.24 | 11.9% | 64 | 254 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +19.4% | +17.8% | +29.5% | +1.41 | 11.4% | 51 | 254 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +14.7% | +13.3% | +24.5% | +1.06 | 10.9% | 35 | 254 |
| ic_blend_wf__ema_rank_s001 | control | +24.8% | +23.1% | +35.2% | +1.93 | 9.2% | 125 | 254 |
| ic_blend_wf__ema_rank_s002 | primary | +22.5% | +21.0% | +33.0% | +1.83 | 10.5% | 108 | 254 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +12.6% | +11.1% | +22.0% | +1.03 | 10.8% | 71 | 254 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +12.0% | +10.4% | +21.4% | +0.98 | 10.6% | 44 | 254 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +5.9% | +4.6% | +15.0% | +0.49 | 10.7% | 37 | 254 |
| ic_blend_wf__ema_raw_s001 | control | +24.8% | +23.1% | +35.2% | +1.93 | 9.2% | 125 | 254 |
| ic_blend_wf__ema_raw_s002 | primary | +23.3% | +21.8% | +33.8% | +1.86 | 11.1% | 99 | 254 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +17.1% | +15.6% | +27.1% | +1.35 | 10.6% | 65 | 254 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +15.9% | +14.3% | +25.7% | +1.29 | 10.5% | 42 | 254 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +13.3% | +12.0% | +23.1% | +0.98 | 10.3% | 33 | 254 |

### base, окно w202501 (ретроспективное расширение)

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +41.0% | n/a | n/a | +1.06 | 20.4% | 145 | 400 |
| catboost_yetirank_wf__ema_rank_s001 | control | -21.0% | -22.2% | -10.8% | -0.48 | 29.1% | 290 | 400 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | -5.4% | -7.1% | +6.6% | -0.04 | 23.6% | 147 | 400 |
| catboost_yetirank_wf__ema_rank_s007 | primary | -7.6% | -9.4% | +3.8% | -0.12 | 23.0% | 135 | 400 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +32.5% | +30.2% | +49.3% | +1.25 | 11.5% | 111 | 400 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +46.1% | +43.6% | +64.7% | +1.58 | 8.2% | 74 | 400 |
| catboost_yetirank_wf__ema_raw_s001 | control | -21.0% | -22.2% | -10.8% | -0.48 | 29.1% | 290 | 400 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +19.3% | +17.3% | +34.5% | +0.64 | 21.2% | 156 | 400 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +27.9% | +25.7% | +44.2% | +0.85 | 21.2% | 127 | 400 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +43.4% | +40.9% | +61.5% | +1.60 | 8.4% | 105 | 400 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +50.1% | +47.7% | +69.4% | +1.19 | 21.8% | 68 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +20.7% | +18.5% | +35.9% | +0.82 | 13.4% | 305 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | +30.7% | +28.6% | +47.4% | +1.16 | 11.7% | 172 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +42.2% | +39.9% | +60.4% | +1.52 | 10.9% | 151 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +24.8% | +22.5% | +40.4% | +0.99 | 11.9% | 137 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +52.9% | +50.4% | +72.4% | +2.04 | 10.7% | 84 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +20.3% | +18.1% | +35.4% | +0.81 | 13.4% | 305 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +13.4% | +11.5% | +27.9% | +0.57 | 18.5% | 165 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +2.1% | +0.4% | +15.1% | +0.16 | 16.8% | 148 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +23.9% | +21.8% | +39.6% | +0.93 | 16.8% | 118 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +30.2% | +28.1% | +46.9% | +1.15 | 15.5% | 79 | 400 |
| equal_rank_wf__ema_rank_s001 | control | +32.2% | +29.5% | +48.5% | +0.94 | 18.3% | 133 | 400 |
| equal_rank_wf__ema_rank_s002 | primary | +36.8% | +33.9% | +53.5% | +1.04 | 18.3% | 108 | 400 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +53.0% | +49.9% | +72.0% | +1.60 | 11.3% | 70 | 400 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +44.5% | +41.6% | +62.6% | +1.42 | 12.3% | 51 | 400 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +31.8% | +28.7% | +47.8% | +1.09 | 14.2% | 35 | 400 |
| equal_rank_wf__ema_raw_s001 | control | +32.2% | +29.5% | +48.5% | +0.94 | 18.3% | 133 | 400 |
| equal_rank_wf__ema_raw_s002 | primary | +34.2% | +31.3% | +50.6% | +0.99 | 18.3% | 95 | 400 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +48.1% | +45.1% | +66.5% | +1.57 | 11.9% | 62 | 400 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +50.0% | +47.0% | +68.8% | +1.60 | 11.6% | 48 | 400 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +30.1% | +27.0% | +45.9% | +1.05 | 14.4% | 32 | 400 |
| ic_blend_wf__ema_rank_s001 | control | +51.9% | +48.8% | +70.6% | +1.37 | 18.3% | 124 | 400 |
| ic_blend_wf__ema_rank_s002 | primary | +50.4% | +47.5% | +69.2% | +1.36 | 18.3% | 104 | 400 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +35.6% | +32.9% | +52.4% | +1.25 | 10.9% | 63 | 400 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +48.6% | +45.6% | +67.1% | +1.60 | 10.9% | 41 | 400 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +31.3% | +28.6% | +47.7% | +1.11 | 11.3% | 32 | 400 |
| ic_blend_wf__ema_raw_s001 | control | +51.9% | +48.8% | +70.6% | +1.37 | 18.3% | 124 | 400 |
| ic_blend_wf__ema_raw_s002 | primary | +58.8% | +55.8% | +78.7% | +1.84 | 11.1% | 94 | 400 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +48.1% | +45.3% | +66.7% | +1.61 | 10.6% | 62 | 400 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +52.5% | +49.4% | +71.6% | +1.71 | 10.5% | 43 | 400 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +37.1% | +34.4% | +54.4% | +1.27 | 11.0% | 27 | 400 |

### base, окно w202601 (ретроспективное расширение)

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +14.5% | n/a | n/a | +0.87 | 20.4% | 159 | 146 |
| catboost_yetirank_wf__ema_rank_s001 | control | -14.2% | -14.7% | -11.0% | -0.50 | 29.1% | 281 | 146 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | -14.0% | -14.6% | -10.9% | -0.63 | 23.6% | 140 | 146 |
| catboost_yetirank_wf__ema_rank_s007 | primary | -12.2% | -12.7% | -9.0% | -0.52 | 23.0% | 130 | 146 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +10.6% | +9.9% | +14.6% | +0.97 | 8.7% | 106 | 146 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +14.7% | +14.0% | +18.9% | +1.20 | 8.2% | 67 | 146 |
| catboost_yetirank_wf__ema_raw_s001 | control | -14.2% | -14.7% | -11.0% | -0.50 | 29.1% | 281 | 146 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | -6.9% | -7.4% | -3.5% | -0.24 | 21.2% | 147 | 146 |
| catboost_yetirank_wf__ema_raw_s007 | primary | -2.0% | -2.6% | +1.6% | +0.06 | 21.2% | 126 | 146 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +11.8% | +11.0% | +15.8% | +1.09 | 8.0% | 96 | 146 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +11.5% | +10.8% | +15.6% | +0.70 | 21.8% | 66 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +4.3% | +3.7% | +8.1% | +0.44 | 13.4% | 310 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | +14.3% | +13.6% | +18.5% | +1.25 | 8.9% | 167 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +21.5% | +20.7% | +25.9% | +1.79 | 9.6% | 155 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +6.9% | +5.9% | +10.5% | +0.67 | 11.9% | 133 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +14.6% | +14.0% | +18.8% | +1.44 | 8.7% | 78 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +4.3% | +3.7% | +8.1% | +0.44 | 13.4% | 310 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | -7.7% | -8.4% | -4.5% | -0.53 | 18.5% | 180 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | -10.2% | -10.8% | -7.0% | -0.74 | 16.8% | 166 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +0.9% | +0.2% | +4.4% | +0.18 | 16.8% | 125 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +8.5% | +7.9% | +12.5% | +0.81 | 13.2% | 76 | 146 |
| equal_rank_wf__ema_rank_s001 | control | +13.7% | +12.9% | +17.7% | +0.87 | 18.3% | 130 | 146 |
| equal_rank_wf__ema_rank_s002 | primary | +18.2% | +17.4% | +22.4% | +1.08 | 18.3% | 110 | 146 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +25.1% | +24.3% | +29.6% | +1.72 | 9.7% | 66 | 146 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +22.4% | +21.6% | +26.8% | +1.63 | 9.7% | 42 | 146 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +17.2% | +16.1% | +21.1% | +1.36 | 9.7% | 27 | 146 |
| equal_rank_wf__ema_raw_s001 | control | +13.7% | +12.9% | +17.7% | +0.87 | 18.3% | 130 | 146 |
| equal_rank_wf__ema_raw_s002 | primary | +20.2% | +19.4% | +24.5% | +1.19 | 18.3% | 95 | 146 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +27.6% | +26.8% | +32.2% | +2.02 | 9.4% | 59 | 146 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +25.6% | +24.8% | +30.2% | +1.90 | 9.4% | 43 | 146 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +13.5% | +12.2% | +17.0% | +1.09 | 9.4% | 27 | 146 |
| ic_blend_wf__ema_rank_s001 | control | +21.7% | +20.9% | +26.0% | +1.26 | 18.3% | 123 | 146 |
| ic_blend_wf__ema_rank_s002 | primary | +22.7% | +21.9% | +27.1% | +1.32 | 18.3% | 97 | 146 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +20.4% | +19.6% | +24.8% | +1.56 | 10.9% | 50 | 146 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +32.7% | +31.8% | +37.5% | +2.33 | 10.9% | 36 | 146 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +24.0% | +22.9% | +28.3% | +1.85 | 9.7% | 24 | 146 |
| ic_blend_wf__ema_raw_s001 | control | +21.7% | +20.9% | +26.0% | +1.26 | 18.3% | 123 | 146 |
| ic_blend_wf__ema_raw_s002 | primary | +28.8% | +27.9% | +33.4% | +2.03 | 9.4% | 85 | 146 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +26.5% | +25.6% | +31.0% | +2.00 | 9.7% | 55 | 146 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +31.6% | +30.7% | +36.4% | +2.27 | 9.7% | 44 | 146 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +21.0% | +20.0% | +25.3% | +1.66 | 9.7% | 18 | 146 |

### base, окно w202603 (ретроспективное расширение)

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +18.8% | n/a | n/a | +1.24 | 20.4% | 160 | 108 |
| catboost_yetirank_wf__ema_rank_s001 | control | -3.9% | -4.3% | -1.4% | +0.02 | 29.1% | 268 | 108 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | -7.6% | -8.0% | -5.2% | -0.30 | 23.6% | 136 | 108 |
| catboost_yetirank_wf__ema_rank_s007 | primary | -7.4% | -7.8% | -5.0% | -0.29 | 23.0% | 127 | 108 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +16.1% | +15.5% | +19.0% | +1.73 | 8.7% | 98 | 108 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +18.5% | +17.9% | +21.6% | +1.83 | 8.2% | 62 | 108 |
| catboost_yetirank_wf__ema_raw_s001 | control | -3.9% | -4.3% | -1.4% | +0.02 | 29.1% | 268 | 108 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +2.8% | +2.3% | +5.4% | +0.37 | 21.2% | 142 | 108 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +2.9% | +2.4% | +5.5% | +0.38 | 21.2% | 120 | 108 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +17.7% | +17.1% | +20.7% | +1.94 | 8.0% | 85 | 108 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +16.2% | +15.8% | +19.3% | +1.06 | 21.8% | 55 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +18.8% | +18.2% | +21.8% | +1.95 | 8.5% | 309 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | +18.9% | +18.4% | +22.0% | +2.08 | 6.7% | 165 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +27.5% | +26.9% | +30.7% | +3.09 | 5.0% | 156 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +18.5% | +17.6% | +21.2% | +2.22 | 5.3% | 130 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +20.0% | +19.5% | +23.2% | +2.48 | 6.1% | 77 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +18.8% | +18.2% | +21.8% | +1.95 | 8.5% | 309 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +3.3% | +2.8% | +5.9% | +0.46 | 9.8% | 172 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +0.6% | +0.1% | +3.1% | +0.18 | 10.8% | 159 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +13.0% | +12.3% | +15.7% | +1.49 | 8.3% | 123 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +14.5% | +13.9% | +17.4% | +1.59 | 10.3% | 80 | 108 |
| equal_rank_wf__ema_rank_s001 | control | +16.1% | +15.5% | +19.0% | +1.15 | 18.3% | 134 | 108 |
| equal_rank_wf__ema_rank_s002 | primary | +18.7% | +18.1% | +21.6% | +1.30 | 18.3% | 115 | 108 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +29.5% | +28.8% | +32.7% | +2.34 | 9.7% | 65 | 108 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +27.6% | +27.0% | +30.9% | +2.35 | 9.7% | 38 | 108 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +21.7% | +20.6% | +24.4% | +1.99 | 9.7% | 22 | 108 |
| equal_rank_wf__ema_raw_s001 | control | +16.1% | +15.5% | +19.0% | +1.15 | 18.3% | 134 | 108 |
| equal_rank_wf__ema_raw_s002 | primary | +21.4% | +20.8% | +24.5% | +1.47 | 18.3% | 100 | 108 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +32.1% | +31.4% | +35.5% | +2.76 | 9.4% | 59 | 108 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +29.9% | +29.2% | +33.1% | +2.60 | 9.4% | 43 | 108 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +16.9% | +15.7% | +19.3% | +1.58 | 9.4% | 24 | 108 |
| ic_blend_wf__ema_rank_s001 | control | +24.4% | +23.8% | +27.5% | +1.64 | 18.3% | 135 | 108 |
| ic_blend_wf__ema_rank_s002 | primary | +24.6% | +24.0% | +27.7% | +1.67 | 18.3% | 109 | 108 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +22.9% | +22.2% | +26.0% | +2.06 | 10.9% | 54 | 108 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +37.6% | +36.9% | +41.1% | +3.17 | 10.9% | 36 | 108 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +28.8% | +27.9% | +31.9% | +2.63 | 9.7% | 18 | 108 |
| ic_blend_wf__ema_raw_s001 | control | +24.4% | +23.8% | +27.5% | +1.64 | 18.3% | 135 | 108 |
| ic_blend_wf__ema_raw_s002 | primary | +31.3% | +30.6% | +34.6% | +2.62 | 9.4% | 99 | 108 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +29.1% | +28.4% | +32.4% | +2.61 | 9.7% | 61 | 108 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +36.0% | +35.3% | +39.5% | +3.07 | 9.7% | 47 | 108 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +25.6% | +24.7% | +28.7% | +2.39 | 9.7% | 16 | 108 |

### strong, окно fit

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +35.1% | n/a | n/a | +0.29 | 50.7% | 141 | 2249 |
| catboost_yetirank_wf__ema_rank_s001 | control | -44.6% | -50.5% | -27.6% | -0.32 | 52.0% | 283 | 2249 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | -16.6% | -25.3% | +9.3% | -0.05 | 55.2% | 161 | 2249 |
| catboost_yetirank_wf__ema_rank_s007 | primary | -22.2% | -30.6% | +1.5% | -0.10 | 54.6% | 138 | 2249 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +7.8% | -4.1% | +40.2% | +0.13 | 48.0% | 119 | 2249 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +18.4% | +5.4% | +54.0% | +0.20 | 33.3% | 83 | 2249 |
| catboost_yetirank_wf__ema_raw_s001 | control | -44.6% | -50.5% | -27.6% | -0.32 | 52.0% | 283 | 2249 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | -22.3% | -30.1% | +2.2% | -0.09 | 52.6% | 158 | 2249 |
| catboost_yetirank_wf__ema_raw_s007 | primary | -10.7% | -20.2% | +16.7% | +0.00 | 53.0% | 134 | 2249 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | -7.8% | -17.2% | +21.1% | +0.02 | 53.8% | 115 | 2249 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +49.3% | +33.4% | +95.2% | +0.37 | 30.9% | 74 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +31.5% | +17.0% | +71.0% | +0.28 | 33.5% | 289 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | +17.8% | +5.1% | +53.7% | +0.20 | 54.6% | 159 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +36.8% | +22.3% | +78.8% | +0.30 | 52.4% | 136 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +108.0% | +85.7% | +171.9% | +0.59 | 36.7% | 116 | 2249 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +121.8% | +96.3% | +186.8% | +0.63 | 34.1% | 82 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +31.6% | +17.0% | +71.1% | +0.28 | 33.5% | 289 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +78.7% | +58.8% | +132.2% | +0.51 | 43.1% | 159 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +76.1% | +56.6% | +128.9% | +0.49 | 44.1% | 135 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +89.7% | +68.6% | +146.4% | +0.54 | 38.9% | 115 | 2249 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +22.0% | +8.4% | +58.4% | +0.22 | 45.1% | 76 | 2249 |
| equal_rank_wf__ema_rank_s001 | control | +14.7% | +3.0% | +50.7% | +0.18 | 52.8% | 144 | 2249 |
| equal_rank_wf__ema_rank_s002 | primary | +8.5% | -2.6% | +42.4% | +0.14 | 57.5% | 125 | 2249 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +8.7% | -2.7% | +42.3% | +0.14 | 60.0% | 85 | 2249 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +54.3% | +39.2% | +103.6% | +0.38 | 53.2% | 62 | 2249 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +21.6% | +9.6% | +60.6% | +0.22 | 49.4% | 46 | 2249 |
| equal_rank_wf__ema_raw_s001 | control | +14.7% | +3.0% | +50.7% | +0.18 | 52.8% | 144 | 2249 |
| equal_rank_wf__ema_raw_s002 | primary | +25.0% | +12.1% | +64.0% | +0.24 | 60.7% | 107 | 2249 |
| equal_rank_wf__ema_raw_s005 | sensitivity | -10.6% | -19.8% | +17.3% | +0.00 | 62.3% | 75 | 2249 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +66.7% | +50.0% | +119.4% | +0.42 | 51.9% | 57 | 2249 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +17.8% | +6.0% | +54.9% | +0.19 | 49.6% | 42 | 2249 |
| ic_blend_wf__ema_rank_s001 | control | +18.7% | +6.4% | +55.5% | +0.20 | 56.6% | 144 | 2249 |
| ic_blend_wf__ema_rank_s002 | primary | -1.7% | -11.8% | +29.0% | +0.07 | 57.7% | 125 | 2249 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +86.4% | +67.2% | +144.5% | +0.49 | 48.8% | 85 | 2249 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +152.9% | +128.0% | +233.3% | +0.72 | 42.4% | 63 | 2249 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +76.9% | +59.4% | +133.5% | +0.45 | 35.2% | 47 | 2249 |
| ic_blend_wf__ema_raw_s001 | control | +18.7% | +6.4% | +55.5% | +0.20 | 56.6% | 144 | 2249 |
| ic_blend_wf__ema_raw_s002 | primary | +34.9% | +20.9% | +76.8% | +0.29 | 58.8% | 109 | 2249 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +103.9% | +83.2% | +167.8% | +0.55 | 49.8% | 75 | 2249 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +122.0% | +99.3% | +191.5% | +0.62 | 44.3% | 59 | 2249 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +48.4% | +33.5% | +94.9% | +0.33 | 48.0% | 43 | 2249 |

### strong, окно val

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +97.6% | n/a | n/a | +2.87 | 6.0% | 145 | 510 |
| catboost_yetirank_wf__ema_rank_s001 | control | +19.4% | +16.5% | +33.2% | +0.72 | 12.1% | 273 | 510 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | +26.8% | +23.4% | +41.2% | +0.94 | 9.9% | 151 | 510 |
| catboost_yetirank_wf__ema_rank_s007 | primary | +18.6% | +15.5% | +32.1% | +0.69 | 13.2% | 130 | 510 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +18.6% | +15.5% | +32.2% | +0.71 | 13.4% | 114 | 510 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | -0.1% | -2.5% | +11.6% | +0.07 | 15.4% | 78 | 510 |
| catboost_yetirank_wf__ema_raw_s001 | control | +19.4% | +16.5% | +33.2% | +0.72 | 12.1% | 273 | 510 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +28.6% | +25.4% | +43.5% | +1.00 | 11.6% | 136 | 510 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +10.7% | +7.6% | +23.2% | +0.45 | 14.2% | 116 | 510 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +0.6% | -1.8% | +12.3% | +0.09 | 17.2% | 95 | 510 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | -11.7% | -13.7% | -1.2% | -0.38 | 26.3% | 65 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +22.5% | +19.5% | +36.8% | +0.76 | 14.3% | 265 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | +30.3% | +27.5% | +45.9% | +1.09 | 13.1% | 142 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +50.7% | +47.4% | +68.7% | +1.62 | 9.8% | 124 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +18.6% | +15.8% | +32.5% | +0.65 | 18.9% | 105 | 510 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +19.7% | +16.7% | +33.5% | +0.67 | 16.2% | 77 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +22.5% | +19.5% | +36.8% | +0.76 | 14.3% | 265 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +69.5% | +65.7% | +89.6% | +1.98 | 11.4% | 134 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +60.6% | +57.2% | +79.9% | +1.80 | 9.5% | 119 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +28.3% | +25.6% | +43.7% | +0.96 | 11.3% | 101 | 510 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +42.5% | +39.5% | +59.5% | +1.30 | 9.2% | 74 | 510 |
| equal_rank_wf__ema_rank_s001 | control | +87.4% | +82.3% | +108.5% | +2.44 | 8.0% | 143 | 510 |
| equal_rank_wf__ema_rank_s002 | primary | +82.4% | +77.4% | +103.0% | +2.38 | 7.9% | 127 | 510 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +43.9% | +40.2% | +60.4% | +1.43 | 12.6% | 92 | 510 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +58.0% | +53.9% | +76.1% | +1.81 | 12.1% | 67 | 510 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +54.8% | +51.1% | +72.8% | +1.71 | 10.4% | 48 | 510 |
| equal_rank_wf__ema_raw_s001 | control | +87.4% | +82.3% | +108.5% | +2.44 | 8.0% | 143 | 510 |
| equal_rank_wf__ema_raw_s002 | primary | +81.8% | +76.8% | +102.3% | +2.36 | 8.3% | 113 | 510 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +49.6% | +45.6% | +66.5% | +1.58 | 11.0% | 77 | 510 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +67.7% | +63.7% | +87.2% | +2.02 | 11.0% | 60 | 510 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +45.4% | +41.9% | +62.4% | +1.49 | 10.8% | 48 | 510 |
| ic_blend_wf__ema_rank_s001 | control | +88.3% | +83.2% | +109.6% | +2.44 | 10.0% | 130 | 510 |
| ic_blend_wf__ema_rank_s002 | primary | +83.4% | +78.4% | +104.1% | +2.33 | 9.9% | 118 | 510 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +60.8% | +56.7% | +79.3% | +1.91 | 9.1% | 79 | 510 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +59.8% | +55.9% | +78.3% | +1.85 | 9.0% | 56 | 510 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +66.2% | +62.0% | +85.4% | +1.96 | 11.4% | 45 | 510 |
| ic_blend_wf__ema_raw_s001 | control | +88.3% | +83.2% | +109.6% | +2.44 | 10.0% | 130 | 510 |
| ic_blend_wf__ema_raw_s002 | primary | +78.5% | +73.6% | +98.6% | +2.24 | 9.9% | 101 | 510 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +80.3% | +75.9% | +101.2% | +2.33 | 8.2% | 73 | 510 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +73.6% | +69.7% | +94.1% | +2.14 | 8.8% | 52 | 510 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +52.5% | +48.7% | +70.2% | +1.59 | 11.8% | 44 | 510 |

### strong, окно w2025only (ретроспективное расширение)

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| catboost_yetirank_wf__ema_rank_s001 | control | +19.3% | +18.0% | +29.6% | +1.52 | 7.4% | 265 | 254 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | +14.7% | +13.3% | +24.5% | +1.23 | 6.2% | 142 | 254 |
| catboost_yetirank_wf__ema_rank_s007 | primary | +16.1% | +14.7% | +26.0% | +1.33 | 7.5% | 123 | 254 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +17.6% | +16.0% | +27.4% | +1.39 | 8.1% | 108 | 254 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +25.4% | +24.0% | +36.1% | +2.01 | 7.8% | 69 | 254 |
| catboost_yetirank_wf__ema_raw_s001 | control | +19.3% | +18.0% | +29.6% | +1.52 | 7.4% | 265 | 254 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +23.1% | +21.8% | +33.7% | +1.78 | 8.3% | 129 | 254 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +18.7% | +17.4% | +28.9% | +1.55 | 5.0% | 117 | 254 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +22.9% | +21.6% | +33.5% | +1.83 | 5.7% | 92 | 254 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +16.9% | +15.6% | +26.9% | +1.38 | 5.4% | 58 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | -2.3% | -3.3% | +6.2% | -0.18 | 9.3% | 292 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | -1.2% | -2.3% | +7.3% | -0.06 | 8.1% | 153 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +1.3% | +0.0% | +9.9% | +0.17 | 9.6% | 130 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +8.3% | +6.9% | +17.4% | +0.78 | 6.4% | 110 | 254 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | -1.5% | -2.7% | +6.9% | -0.06 | 7.9% | 73 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | -3.8% | -4.8% | +4.6% | -0.34 | 9.3% | 292 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +0.7% | -0.3% | +9.5% | +0.12 | 8.9% | 143 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +16.1% | +14.9% | +26.2% | +1.46 | 7.1% | 126 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +15.4% | +13.8% | +25.0% | +1.39 | 6.0% | 100 | 254 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +4.8% | +3.1% | +13.2% | +0.45 | 7.0% | 58 | 254 |
| equal_rank_wf__ema_rank_s001 | control | +19.8% | +18.1% | +29.8% | +1.52 | 8.7% | 114 | 254 |
| equal_rank_wf__ema_rank_s002 | primary | +26.8% | +25.0% | +37.3% | +1.96 | 8.2% | 96 | 254 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +22.1% | +20.5% | +32.3% | +1.63 | 9.4% | 66 | 254 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +21.1% | +19.5% | +31.3% | +1.52 | 11.2% | 51 | 254 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +18.7% | +17.2% | +28.8% | +1.32 | 10.6% | 34 | 254 |
| equal_rank_wf__ema_raw_s001 | control | +19.8% | +18.1% | +29.8% | +1.52 | 8.7% | 114 | 254 |
| equal_rank_wf__ema_raw_s002 | primary | +24.6% | +22.9% | +35.0% | +1.87 | 8.8% | 90 | 254 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +20.0% | +18.3% | +30.1% | +1.46 | 11.3% | 59 | 254 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +32.7% | +30.9% | +43.9% | +2.24 | 8.9% | 46 | 254 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +16.8% | +15.4% | +26.8% | +1.17 | 10.8% | 35 | 254 |
| ic_blend_wf__ema_rank_s001 | control | +19.3% | +17.9% | +29.6% | +1.53 | 10.8% | 104 | 254 |
| ic_blend_wf__ema_rank_s002 | primary | +21.7% | +20.3% | +32.2% | +1.69 | 10.8% | 91 | 254 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +14.9% | +13.5% | +24.7% | +1.14 | 13.2% | 61 | 254 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +17.6% | +16.1% | +27.7% | +1.39 | 10.6% | 46 | 254 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +13.3% | +11.8% | +22.9% | +0.98 | 11.1% | 37 | 254 |
| ic_blend_wf__ema_raw_s001 | control | +19.3% | +17.9% | +29.6% | +1.53 | 10.8% | 104 | 254 |
| ic_blend_wf__ema_raw_s002 | primary | +13.9% | +12.5% | +23.7% | +1.15 | 12.5% | 85 | 254 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +14.3% | +12.9% | +24.0% | +1.15 | 11.8% | 57 | 254 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +16.0% | +14.5% | +25.9% | +1.29 | 10.2% | 44 | 254 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +13.0% | +11.7% | +22.8% | +0.94 | 11.8% | 35 | 254 |

### strong, окно w202501 (ретроспективное расширение)

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +41.9% | n/a | n/a | +1.07 | 18.3% | 122 | 400 |
| catboost_yetirank_wf__ema_rank_s001 | control | -6.2% | -8.0% | +5.5% | -0.18 | 23.0% | 265 | 400 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | +13.1% | +10.4% | +26.5% | +0.60 | 10.8% | 138 | 400 |
| catboost_yetirank_wf__ema_rank_s007 | primary | +15.8% | +13.0% | +29.5% | +0.70 | 11.0% | 124 | 400 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +18.8% | +15.7% | +32.6% | +0.74 | 11.7% | 105 | 400 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +30.7% | +28.3% | +47.1% | +1.19 | 9.7% | 69 | 400 |
| catboost_yetirank_wf__ema_raw_s001 | control | -6.2% | -8.0% | +5.5% | -0.18 | 23.0% | 265 | 400 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +24.4% | +21.6% | +39.4% | +1.03 | 10.8% | 136 | 400 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +19.3% | +16.5% | +33.6% | +0.84 | 11.7% | 119 | 400 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +34.3% | +31.9% | +51.2% | +1.31 | 9.7% | 91 | 400 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +21.7% | +19.7% | +37.2% | +0.85 | 10.6% | 58 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +8.5% | +6.7% | +22.3% | +0.44 | 12.3% | 297 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | -3.6% | -5.3% | +8.6% | -0.09 | 17.0% | 157 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | -4.0% | -5.8% | +8.0% | -0.11 | 15.5% | 134 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +3.4% | +1.4% | +16.3% | +0.22 | 17.8% | 112 | 400 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | -2.3% | -4.1% | +9.9% | -0.03 | 17.2% | 71 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +6.8% | +5.0% | +20.4% | +0.36 | 12.3% | 297 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +3.2% | +1.4% | +16.3% | +0.21 | 11.6% | 150 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +22.8% | +20.6% | +38.3% | +1.01 | 15.4% | 127 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +18.9% | +16.0% | +33.0% | +0.86 | 15.8% | 98 | 400 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +13.5% | +11.0% | +27.2% | +0.68 | 13.5% | 60 | 400 |
| equal_rank_wf__ema_rank_s001 | control | +29.0% | +26.3% | +44.9% | +0.88 | 16.4% | 118 | 400 |
| equal_rank_wf__ema_rank_s002 | primary | +57.1% | +53.8% | +76.5% | +1.52 | 15.5% | 100 | 400 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +49.8% | +46.7% | +68.3% | +1.26 | 18.3% | 65 | 400 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +40.4% | +36.9% | +57.1% | +1.26 | 15.4% | 49 | 400 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +36.1% | +33.2% | +52.9% | +1.15 | 12.2% | 34 | 400 |
| equal_rank_wf__ema_raw_s001 | control | +29.0% | +26.3% | +44.9% | +0.88 | 16.4% | 118 | 400 |
| equal_rank_wf__ema_raw_s002 | primary | +51.9% | +48.8% | +70.7% | +1.42 | 15.5% | 90 | 400 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +58.9% | +55.6% | +78.5% | +1.46 | 15.8% | 58 | 400 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +57.7% | +53.7% | +76.5% | +1.69 | 10.9% | 46 | 400 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +35.9% | +32.8% | +52.5% | +1.18 | 12.9% | 34 | 400 |
| ic_blend_wf__ema_rank_s001 | control | +54.2% | +51.4% | +73.7% | +1.51 | 15.5% | 101 | 400 |
| ic_blend_wf__ema_rank_s002 | primary | +51.8% | +48.9% | +70.9% | +1.45 | 15.9% | 91 | 400 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +39.3% | +36.6% | +56.8% | +1.30 | 13.2% | 58 | 400 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +46.3% | +42.5% | +63.6% | +1.50 | 10.9% | 44 | 400 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +27.9% | +24.7% | +43.2% | +0.98 | 14.8% | 32 | 400 |
| ic_blend_wf__ema_raw_s001 | control | +54.2% | +51.4% | +73.7% | +1.51 | 15.5% | 101 | 400 |
| ic_blend_wf__ema_raw_s002 | primary | +37.8% | +35.2% | +55.1% | +1.15 | 15.9% | 80 | 400 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +46.6% | +43.8% | +65.0% | +1.56 | 11.8% | 55 | 400 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +47.1% | +43.4% | +64.7% | +1.59 | 10.6% | 41 | 400 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +36.9% | +34.2% | +54.1% | +1.24 | 15.1% | 30 | 400 |

### strong, окно w202601 (ретроспективное расширение)

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +14.5% | n/a | n/a | +0.86 | 18.3% | 127 | 146 |
| catboost_yetirank_wf__ema_rank_s001 | control | -21.3% | -22.0% | -18.6% | -1.97 | 23.0% | 264 | 146 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | -1.4% | -2.6% | +1.5% | -0.04 | 10.6% | 131 | 146 |
| catboost_yetirank_wf__ema_rank_s007 | primary | -0.2% | -1.5% | +2.7% | +0.07 | 11.0% | 125 | 146 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +1.0% | -0.3% | +3.9% | +0.19 | 11.7% | 101 | 146 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +4.2% | +3.5% | +8.0% | +0.46 | 9.7% | 68 | 146 |
| catboost_yetirank_wf__ema_raw_s001 | control | -21.3% | -22.0% | -18.6% | -1.97 | 23.0% | 264 | 146 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +1.1% | -0.1% | +4.1% | +0.19 | 10.8% | 148 | 146 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +0.5% | -0.8% | +3.5% | +0.14 | 11.7% | 122 | 146 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +9.3% | +8.5% | +13.1% | +0.87 | 9.7% | 90 | 146 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +4.1% | +3.6% | +8.0% | +0.43 | 10.6% | 57 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +11.0% | +10.3% | +15.0% | +1.03 | 12.3% | 306 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | -2.4% | -3.0% | +1.1% | -0.13 | 12.4% | 164 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | -5.2% | -5.8% | -1.8% | -0.42 | 13.4% | 140 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | -4.5% | -5.2% | -1.1% | -0.32 | 16.6% | 114 | 146 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | -0.8% | -1.5% | +2.7% | +0.01 | 11.2% | 67 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +11.0% | +10.3% | +15.0% | +1.03 | 12.3% | 306 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +2.4% | +1.7% | +6.1% | +0.32 | 11.6% | 162 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +5.8% | +5.0% | +9.5% | +0.63 | 15.4% | 129 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +3.1% | +1.9% | +6.3% | +0.38 | 14.4% | 95 | 146 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +8.4% | +7.6% | +12.2% | +1.00 | 10.0% | 65 | 146 |
| equal_rank_wf__ema_rank_s001 | control | +7.6% | +6.9% | +11.5% | +0.58 | 16.4% | 126 | 146 |
| equal_rank_wf__ema_rank_s002 | primary | +23.9% | +23.1% | +28.4% | +1.43 | 15.5% | 108 | 146 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +22.7% | +21.8% | +27.0% | +1.24 | 18.3% | 65 | 146 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +16.0% | +14.6% | +19.5% | +1.15 | 10.9% | 45 | 146 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +14.6% | +13.7% | +18.6% | +1.09 | 10.9% | 34 | 146 |
| equal_rank_wf__ema_raw_s001 | control | +7.6% | +6.9% | +11.5% | +0.58 | 16.4% | 126 | 146 |
| equal_rank_wf__ema_raw_s002 | primary | +21.9% | +21.1% | +26.3% | +1.33 | 15.5% | 90 | 146 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +32.4% | +31.5% | +37.1% | +1.70 | 15.8% | 57 | 146 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +18.9% | +17.5% | +22.5% | +1.34 | 9.7% | 45 | 146 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +16.4% | +15.1% | +20.1% | +1.26 | 9.7% | 32 | 146 |
| ic_blend_wf__ema_rank_s001 | control | +29.2% | +28.4% | +33.9% | +1.74 | 15.5% | 95 | 146 |
| ic_blend_wf__ema_rank_s002 | primary | +24.7% | +23.8% | +29.1% | +1.50 | 15.9% | 90 | 146 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +21.2% | +20.4% | +25.6% | +1.56 | 10.9% | 54 | 146 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +24.4% | +22.8% | +28.0% | +1.75 | 10.9% | 42 | 146 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +12.9% | +11.5% | +16.4% | +1.04 | 10.9% | 23 | 146 |
| ic_blend_wf__ema_raw_s001 | control | +29.2% | +28.4% | +33.9% | +1.74 | 15.5% | 95 | 146 |
| ic_blend_wf__ema_raw_s002 | primary | +21.0% | +20.2% | +25.3% | +1.33 | 15.9% | 73 | 146 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +28.3% | +27.5% | +32.9% | +2.09 | 9.7% | 51 | 146 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +26.8% | +25.2% | +30.6% | +2.01 | 9.7% | 36 | 146 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +21.2% | +20.1% | +25.3% | +1.64 | 9.7% | 22 | 146 |

### strong, окно w202603 (ретроспективное расширение)

| вариант | роль | net_pnl net | honest | ruonia | sharpe(net) | mdd(net) | оборот | дней |
|---|---|---|---|---|---|---|---|---|
| equal_rank_fit (якорь) | anchor | +18.5% | n/a | n/a | +1.20 | 18.3% | 129 | 108 |
| catboost_yetirank_wf__ema_rank_s001 | control | -12.1% | -12.6% | -10.0% | -1.35 | 18.9% | 253 | 108 |
| catboost_yetirank_wf__ema_rank_s005 | sensitivity | +5.9% | +4.8% | +8.0% | +0.77 | 9.2% | 129 | 108 |
| catboost_yetirank_wf__ema_rank_s007 | primary | +8.2% | +7.0% | +10.2% | +1.01 | 9.2% | 123 | 108 |
| catboost_yetirank_wf__ema_rank_s010 | sensitivity | +8.9% | +7.7% | +10.9% | +0.95 | 11.7% | 100 | 108 |
| catboost_yetirank_wf__ema_rank_s021 | sensitivity | +9.0% | +8.4% | +11.7% | +1.03 | 9.7% | 64 | 108 |
| catboost_yetirank_wf__ema_raw_s001 | control | -12.1% | -12.6% | -10.0% | -1.35 | 18.9% | 253 | 108 |
| catboost_yetirank_wf__ema_raw_s005 | sensitivity | +9.0% | +7.9% | +11.2% | +1.17 | 7.5% | 150 | 108 |
| catboost_yetirank_wf__ema_raw_s007 | primary | +10.0% | +8.8% | +12.0% | +1.22 | 9.6% | 127 | 108 |
| catboost_yetirank_wf__ema_raw_s010 | sensitivity | +17.4% | +16.7% | +20.3% | +1.86 | 9.2% | 94 | 108 |
| catboost_yetirank_wf__ema_raw_s021 | sensitivity | +13.7% | +13.2% | +16.7% | +1.40 | 10.3% | 49 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s001 | control | +17.0% | +16.4% | +19.9% | +1.85 | 12.3% | 304 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s005 | sensitivity | +6.7% | +6.2% | +9.4% | +0.99 | 10.2% | 177 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s007 | primary | +4.8% | +4.3% | +7.4% | +0.78 | 7.9% | 150 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s010 | sensitivity | +10.0% | +9.4% | +12.8% | +1.43 | 7.7% | 125 | 108 |
| dual_catboost_yetirank_wf__ema_rank_s021 | sensitivity | +7.9% | +7.3% | +10.6% | +1.08 | 9.2% | 72 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s001 | control | +17.0% | +16.4% | +19.9% | +1.85 | 12.3% | 304 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s005 | sensitivity | +8.2% | +7.6% | +10.9% | +1.19 | 9.4% | 172 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s007 | primary | +20.3% | +19.6% | +23.2% | +2.71 | 5.3% | 145 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s010 | sensitivity | +15.5% | +14.4% | +17.9% | +2.24 | 5.0% | 110 | 108 |
| dual_catboost_yetirank_wf__ema_raw_s021 | sensitivity | +13.5% | +12.9% | +16.3% | +2.00 | 6.7% | 76 | 108 |
| equal_rank_wf__ema_rank_s001 | control | +9.8% | +9.3% | +12.6% | +0.81 | 16.4% | 124 | 108 |
| equal_rank_wf__ema_rank_s002 | primary | +25.4% | +24.8% | +28.6% | +1.77 | 15.5% | 104 | 108 |
| equal_rank_wf__ema_rank_s005 | sensitivity | +26.4% | +25.8% | +29.6% | +1.65 | 18.3% | 63 | 108 |
| equal_rank_wf__ema_rank_s010 | sensitivity | +20.8% | +19.6% | +23.2% | +1.71 | 10.9% | 44 | 108 |
| equal_rank_wf__ema_rank_s021 | sensitivity | +17.2% | +16.3% | +19.9% | +1.47 | 10.9% | 32 | 108 |
| equal_rank_wf__ema_raw_s001 | control | +9.8% | +9.3% | +12.6% | +0.81 | 16.4% | 124 | 108 |
| equal_rank_wf__ema_raw_s002 | primary | +22.7% | +22.1% | +25.8% | +1.62 | 15.5% | 85 | 108 |
| equal_rank_wf__ema_raw_s005 | sensitivity | +37.2% | +36.4% | +40.6% | +2.25 | 15.8% | 58 | 108 |
| equal_rank_wf__ema_raw_s010 | sensitivity | +23.0% | +21.7% | +25.5% | +1.90 | 9.7% | 47 | 108 |
| equal_rank_wf__ema_raw_s021 | sensitivity | +19.6% | +18.5% | +22.2% | +1.77 | 9.7% | 34 | 108 |
| ic_blend_wf__ema_rank_s001 | control | +29.2% | +28.6% | +32.5% | +2.06 | 15.5% | 102 | 108 |
| ic_blend_wf__ema_rank_s002 | primary | +25.1% | +24.4% | +28.2% | +1.81 | 15.9% | 94 | 108 |
| ic_blend_wf__ema_rank_s005 | sensitivity | +25.4% | +24.7% | +28.6% | +2.17 | 10.9% | 54 | 108 |
| ic_blend_wf__ema_rank_s010 | sensitivity | +29.1% | +27.6% | +31.6% | +2.45 | 10.9% | 44 | 108 |
| ic_blend_wf__ema_rank_s021 | sensitivity | +18.6% | +17.4% | +21.1% | +1.71 | 10.9% | 22 | 108 |
| ic_blend_wf__ema_raw_s001 | control | +29.2% | +28.6% | +32.5% | +2.06 | 15.5% | 102 | 108 |
| ic_blend_wf__ema_raw_s002 | primary | +24.7% | +24.0% | +27.8% | +1.79 | 15.9% | 78 | 108 |
| ic_blend_wf__ema_raw_s005 | sensitivity | +32.5% | +31.9% | +35.9% | +2.83 | 9.7% | 55 | 108 |
| ic_blend_wf__ema_raw_s010 | sensitivity | +32.5% | +31.0% | +35.1% | +2.86 | 9.7% | 38 | 108 |
| ic_blend_wf__ema_raw_s021 | sensitivity | +27.8% | +26.9% | +30.9% | +2.51 | 9.7% | 21 | 108 |

## Парный moving-block bootstrap

Разность ДНЕВНЫХ чистых доходностей (контур net), блок 21 торговых дней, 5000 выборок, сид 20260820. Из одних и тех же перевыборок взяты квантили 90% (вторичные) и 95% (со-первичные, Бонферрони на семью из двух реализаций). Даты — inner join, пропуски нулями не заполняются.

| набор | окно | вариант | против | дней | средняя разность | 90% CI | 95% CI | P(средн.<=0) |
|---|---|---|---|---|---|---|---|---|
| base | fit | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 2249 | -0.00009 | [-0.00057, +0.00032] | [-0.00068, +0.00039] | 0.597 |
| base | val | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 510 | +0.00027 | [-0.00026, +0.00096] | [-0.00037, +0.00108] | 0.178 |
| base | w2025only | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 254 | -0.00005 | [-0.00079, +0.00117] | [-0.00096, +0.00136] | 0.421 |
| base | w202501 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 400 | -0.00041 | [-0.00105, +0.00047] | [-0.00120, +0.00061] | 0.749 |
| base | w202601 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 146 | -0.00103 | [-0.00226, -0.00008] | [-0.00250, +0.00009] | 0.964 |
| base | w202603 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 108 | -0.00154 | [-0.00295, -0.00033] | [-0.00324, -0.00009] | 0.982 |
| base | fit | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 2249 | -0.00032 | [-0.00077, +0.00013] | [-0.00087, +0.00021] | 0.879 |
| base | val | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 510 | -0.00125 | [-0.00194, -0.00042] | [-0.00209, -0.00028] | 0.994 |
| base | w202501 | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 400 | -0.00086 | [-0.00187, -0.00013] | [-0.00203, +0.00005] | 0.969 |
| base | w202601 | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 146 | -0.00182 | [-0.00275, -0.00096] | [-0.00293, -0.00079] | 1.000 |
| base | w202603 | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 108 | -0.00177 | [-0.00313, -0.00105] | [-0.00339, -0.00086] | 1.000 |
| base | fit | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 2249 | -0.00011 | [-0.00047, +0.00024] | [-0.00055, +0.00031] | 0.709 |
| base | val | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 510 | +0.00002 | [-0.00040, +0.00057] | [-0.00048, +0.00066] | 0.401 |
| base | w2025only | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 254 | +0.00137 | [+0.00070, +0.00223] | [+0.00056, +0.00238] | 0.000 |
| base | w202501 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 400 | +0.00117 | [+0.00038, +0.00168] | [+0.00026, +0.00179] | 0.004 |
| base | w202601 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 146 | +0.00082 | [-0.00088, +0.00140] | [-0.00110, +0.00159] | 0.321 |
| base | w202603 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 108 | +0.00051 | [-0.00154, +0.00110] | [-0.00181, +0.00135] | 0.609 |
| base | fit | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 2249 | -0.00015 | [-0.00042, +0.00010] | [-0.00047, +0.00015] | 0.840 |
| base | val | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 510 | -0.00001 | [-0.00030, +0.00033] | [-0.00037, +0.00039] | 0.445 |
| base | w202501 | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 400 | -0.00014 | [-0.00068, +0.00017] | [-0.00077, +0.00024] | 0.822 |
| base | w202601 | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 146 | +0.00029 | [-0.00050, +0.00056] | [-0.00065, +0.00062] | 0.386 |
| base | w202603 | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 108 | +0.00015 | [-0.00088, +0.00036] | [-0.00101, +0.00044] | 0.682 |
| base | fit | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 2249 | -0.00009 | [-0.00023, +0.00004] | [-0.00026, +0.00007] | 0.853 |
| base | val | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 510 | +0.00006 | [-0.00021, +0.00034] | [-0.00025, +0.00040] | 0.394 |
| base | w2025only | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 254 | -0.00005 | [-0.00026, +0.00020] | [-0.00030, +0.00024] | 0.602 |
| base | w202501 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 400 | +0.00007 | [-0.00026, +0.00032] | [-0.00030, +0.00038] | 0.512 |
| base | w202601 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 146 | +0.00029 | [-0.00051, +0.00087] | [-0.00060, +0.00107] | 0.429 |
| base | w202603 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 108 | +0.00036 | [-0.00076, +0.00112] | [-0.00086, +0.00135] | 0.458 |
| base | fit | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 2249 | -0.00023 | [-0.00071, +0.00018] | [-0.00080, +0.00025] | 0.805 |
| base | val | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 510 | +0.00057 | [+0.00013, +0.00122] | [+0.00001, +0.00134] | 0.024 |
| base | w2025only | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 254 | +0.00006 | [-0.00061, +0.00081] | [-0.00075, +0.00096] | 0.461 |
| base | w202501 | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 400 | +0.00041 | [-0.00046, +0.00110] | [-0.00060, +0.00126] | 0.251 |
| base | w202601 | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 146 | +0.00103 | [-0.00114, +0.00243] | [-0.00147, +0.00274] | 0.265 |
| base | w202603 | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 108 | +0.00063 | [-0.00224, +0.00206] | [-0.00256, +0.00252] | 0.570 |
| base | fit | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 2249 | -0.00047 | [-0.00091, -0.00004] | [-0.00098, +0.00005] | 0.963 |
| base | val | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 510 | -0.00094 | [-0.00160, -0.00009] | [-0.00175, +0.00006] | 0.967 |
| base | w202501 | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 400 | -0.00004 | [-0.00123, +0.00047] | [-0.00137, +0.00065] | 0.776 |
| base | w202601 | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 146 | +0.00024 | [-0.00150, +0.00147] | [-0.00176, +0.00179] | 0.556 |
| base | w202603 | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 108 | +0.00040 | [-0.00232, +0.00124] | [-0.00257, +0.00153] | 0.741 |
| base | fit | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 2249 | -0.00041 | [-0.00085, -0.00002] | [-0.00094, +0.00006] | 0.958 |
| base | val | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 510 | -0.00006 | [-0.00041, +0.00050] | [-0.00048, +0.00059] | 0.450 |
| base | w2025only | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 254 | +0.00052 | [+0.00002, +0.00123] | [-0.00010, +0.00133] | 0.044 |
| base | w202501 | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 400 | +0.00036 | [-0.00042, +0.00095] | [-0.00059, +0.00107] | 0.221 |
| base | w202601 | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 146 | +0.00008 | [-0.00198, +0.00124] | [-0.00239, +0.00150] | 0.547 |
| base | w202603 | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 108 | -0.00045 | [-0.00295, +0.00100] | [-0.00347, +0.00132] | 0.752 |
| base | fit | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 2249 | -0.00013 | [-0.00035, +0.00009] | [-0.00040, +0.00013] | 0.834 |
| base | val | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 510 | -0.00013 | [-0.00045, +0.00023] | [-0.00051, +0.00029] | 0.695 |
| base | w202501 | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 400 | -0.00009 | [-0.00054, +0.00020] | [-0.00062, +0.00026] | 0.761 |
| base | w202601 | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 146 | +0.00018 | [-0.00069, +0.00051] | [-0.00086, +0.00058] | 0.440 |
| base | w202603 | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 108 | -0.00006 | [-0.00112, +0.00018] | [-0.00135, +0.00025] | 0.795 |
| base | fit | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 2249 | -0.00000 | [-0.00012, +0.00012] | [-0.00015, +0.00014] | 0.503 |
| base | val | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 510 | -0.00005 | [-0.00020, +0.00010] | [-0.00023, +0.00013] | 0.708 |
| base | w2025only | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 254 | -0.00007 | [-0.00031, +0.00017] | [-0.00036, +0.00022] | 0.686 |
| base | w202501 | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 400 | -0.00003 | [-0.00022, +0.00020] | [-0.00025, +0.00024] | 0.548 |
| base | w202601 | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 146 | +0.00005 | [-0.00027, +0.00054] | [-0.00035, +0.00063] | 0.303 |
| base | w202603 | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 108 | +0.00001 | [-0.00045, +0.00066] | [-0.00054, +0.00076] | 0.406 |
| base | fit | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 2249 | -0.00002 | [-0.00014, +0.00009] | [-0.00017, +0.00011] | 0.632 |
| base | val | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 510 | +0.00012 | [-0.00005, +0.00030] | [-0.00009, +0.00033] | 0.117 |
| base | w2025only | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 254 | -0.00014 | [-0.00053, +0.00019] | [-0.00063, +0.00025] | 0.738 |
| base | w202501 | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 400 | -0.00005 | [-0.00036, +0.00018] | [-0.00041, +0.00022] | 0.667 |
| base | w202601 | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 146 | +0.00011 | [-0.00033, +0.00046] | [-0.00041, +0.00053] | 0.360 |
| base | w202603 | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 108 | +0.00020 | [-0.00040, +0.00065] | [-0.00049, +0.00074] | 0.327 |
| base | fit | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 2249 | -0.00009 | [-0.00020, +0.00002] | [-0.00022, +0.00004] | 0.912 |
| base | val | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 510 | +0.00011 | [-0.00012, +0.00035] | [-0.00015, +0.00041] | 0.251 |
| base | w2025only | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 254 | +0.00003 | [-0.00010, +0.00019] | [-0.00013, +0.00022] | 0.344 |
| base | w202501 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 400 | +0.00010 | [-0.00020, +0.00031] | [-0.00024, +0.00038] | 0.512 |
| base | w202601 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 146 | +0.00023 | [-0.00055, +0.00080] | [-0.00061, +0.00096] | 0.574 |
| base | w202603 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 108 | +0.00035 | [-0.00071, +0.00112] | [-0.00078, +0.00129] | 0.535 |
| base | fit | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 2249 | +0.00030 | [+0.00008, +0.00054] | [+0.00004, +0.00058] | 0.012 |
| base | val | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 510 | +0.00008 | [-0.00035, +0.00040] | [-0.00044, +0.00045] | 0.412 |
| base | w2025only | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 254 | +0.00085 | [+0.00030, +0.00139] | [+0.00020, +0.00150] | 0.003 |
| base | w202501 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 400 | +0.00081 | [+0.00023, +0.00125] | [+0.00016, +0.00135] | 0.004 |
| base | w202601 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 146 | +0.00074 | [-0.00037, +0.00162] | [-0.00047, +0.00187] | 0.229 |
| base | w202603 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 108 | +0.00096 | [-0.00058, +0.00213] | [-0.00073, +0.00247] | 0.247 |
| base | fit | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 2249 | +0.00014 | [-0.00010, +0.00038] | [-0.00014, +0.00043] | 0.155 |
| base | val | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 510 | -0.00031 | [-0.00080, +0.00012] | [-0.00089, +0.00020] | 0.882 |
| base | w2025only | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 254 | -0.00011 | [-0.00054, +0.00066] | [-0.00066, +0.00075] | 0.401 |
| base | w202501 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 400 | -0.00082 | [-0.00125, -0.00002] | [-0.00137, +0.00009] | 0.956 |
| base | w202601 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 146 | -0.00205 | [-0.00290, -0.00085] | [-0.00315, -0.00071] | 1.000 |
| base | w202603 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 108 | -0.00217 | [-0.00294, -0.00034] | [-0.00323, -0.00022] | 0.996 |
| base | fit | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 2249 | -0.00001 | [-0.00002, +0.00000] | [-0.00002, +0.00000] | 0.859 |
| base | val | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 510 | +0.00003 | [-0.00000, +0.00010] | [-0.00000, +0.00011] | 0.122 |
| base | w2025only | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 254 | +0.00001 | [+0.00000, +0.00004] | [+0.00000, +0.00004] | 0.300 |
| base | w202501 | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 400 | +0.00001 | [+0.00000, +0.00003] | [+0.00000, +0.00003] | 0.320 |
| base | w202601 | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 146 | +0.00000 | [+0.00000, +0.00000] | [+0.00000, +0.00000] | 1.000 |
| base | w202603 | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 108 | +0.00000 | [+0.00000, +0.00000] | [+0.00000, +0.00000] | 1.000 |
| strong | fit | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 2249 | +0.00013 | [-0.00017, +0.00044] | [-0.00024, +0.00049] | 0.264 |
| strong | val | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 510 | +0.00053 | [+0.00018, +0.00102] | [+0.00010, +0.00108] | 0.009 |
| strong | w2025only | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 254 | +0.00074 | [+0.00035, +0.00132] | [+0.00026, +0.00143] | 0.002 |
| strong | w202501 | dual_catboost_yetirank_wf__ema_raw_s007 **<-- первичное** | dual_catboost_yetirank_wf__ema_raw_s001 | 400 | +0.00035 | [-0.00033, +0.00091] | [-0.00046, +0.00101] | 0.195 |
| strong | w202601 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 146 | -0.00034 | [-0.00144, +0.00093] | [-0.00165, +0.00115] | 0.617 |
| strong | w202603 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 108 | +0.00022 | [-0.00138, +0.00091] | [-0.00158, +0.00119] | 0.643 |
| strong | fit | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 2249 | +0.00011 | [-0.00033, +0.00057] | [-0.00043, +0.00067] | 0.345 |
| strong | val | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 510 | -0.00040 | [-0.00076, +0.00026] | [-0.00087, +0.00037] | 0.796 |
| strong | w202501 | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 400 | -0.00044 | [-0.00165, +0.00039] | [-0.00183, +0.00061] | 0.842 |
| strong | w202601 | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 146 | -0.00073 | [-0.00231, +0.00056] | [-0.00256, +0.00082] | 0.840 |
| strong | w202603 | dual_catboost_yetirank_wf__ema_raw_s007 | equal_rank_fit | 108 | -0.00015 | [-0.00243, +0.00064] | [-0.00272, +0.00091] | 0.838 |
| strong | fit | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 2249 | +0.00021 | [-0.00011, +0.00052] | [-0.00017, +0.00058] | 0.145 |
| strong | val | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 510 | -0.00015 | [-0.00040, +0.00034] | [-0.00047, +0.00042] | 0.555 |
| strong | w2025only | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 254 | -0.00002 | [-0.00035, +0.00077] | [-0.00048, +0.00086] | 0.268 |
| strong | w202501 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 400 | +0.00059 | [+0.00002, +0.00118] | [-0.00008, +0.00130] | 0.045 |
| strong | w202601 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 146 | +0.00167 | [+0.00071, +0.00266] | [+0.00057, +0.00288] | 0.000 |
| strong | w202603 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_raw_s001 | 108 | +0.00206 | [+0.00079, +0.00322] | [+0.00059, +0.00346] | 0.002 |
| strong | fit | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 2249 | -0.00004 | [-0.00025, +0.00018] | [-0.00029, +0.00022] | 0.600 |
| strong | val | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 510 | -0.00016 | [-0.00040, +0.00023] | [-0.00046, +0.00029] | 0.660 |
| strong | w202501 | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 400 | +0.00014 | [-0.00037, +0.00051] | [-0.00045, +0.00059] | 0.410 |
| strong | w202601 | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 146 | +0.00035 | [-0.00044, +0.00064] | [-0.00057, +0.00073] | 0.374 |
| strong | w202603 | equal_rank_wf__ema_raw_s002 | equal_rank_fit | 108 | +0.00021 | [-0.00060, +0.00063] | [-0.00073, +0.00074] | 0.470 |
| strong | fit | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 2249 | +0.00006 | [-0.00008, +0.00020] | [-0.00010, +0.00023] | 0.230 |
| strong | val | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 510 | -0.00010 | [-0.00029, +0.00008] | [-0.00033, +0.00012] | 0.839 |
| strong | w2025only | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 254 | -0.00018 | [-0.00048, -0.00001] | [-0.00053, +0.00003] | 0.957 |
| strong | w202501 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 400 | -0.00028 | [-0.00046, -0.00004] | [-0.00050, -0.00000] | 0.976 |
| strong | w202601 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 146 | -0.00045 | [-0.00066, +0.00016] | [-0.00075, +0.00025] | 0.830 |
| strong | w202603 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_raw_s001 | 108 | -0.00033 | [-0.00077, +0.00033] | [-0.00089, +0.00042] | 0.705 |
| strong | fit | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 2249 | +0.00003 | [-0.00027, +0.00032] | [-0.00031, +0.00038] | 0.435 |
| strong | val | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 510 | +0.00040 | [-0.00005, +0.00081] | [-0.00012, +0.00090] | 0.075 |
| strong | w2025only | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 254 | +0.00021 | [-0.00028, +0.00078] | [-0.00038, +0.00086] | 0.232 |
| strong | w202501 | dual_catboost_yetirank_wf__ema_rank_s007 **<-- первичное** | dual_catboost_yetirank_wf__ema_raw_s001 | 400 | -0.00027 | [-0.00090, +0.00035] | [-0.00100, +0.00048] | 0.753 |
| strong | w202601 | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 146 | -0.00109 | [-0.00193, +0.00044] | [-0.00210, +0.00065] | 0.849 |
| strong | w202603 | dual_catboost_yetirank_wf__ema_rank_s007 | dual_catboost_yetirank_wf__ema_raw_s001 | 108 | -0.00106 | [-0.00235, -0.00047] | [-0.00252, -0.00030] | 0.994 |
| strong | fit | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 2249 | +0.00002 | [-0.00041, +0.00044] | [-0.00049, +0.00051] | 0.465 |
| strong | val | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 510 | -0.00053 | [-0.00098, +0.00005] | [-0.00107, +0.00016] | 0.934 |
| strong | w202501 | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 400 | -0.00105 | [-0.00218, -0.00022] | [-0.00235, -0.00000] | 0.975 |
| strong | w202601 | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 146 | -0.00149 | [-0.00283, +0.00004] | [-0.00309, +0.00032] | 0.945 |
| strong | w202603 | dual_catboost_yetirank_wf__ema_rank_s007 | equal_rank_fit | 108 | -0.00143 | [-0.00347, -0.00069] | [-0.00371, -0.00038] | 0.990 |
| strong | fit | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 2249 | +0.00015 | [-0.00022, +0.00048] | [-0.00028, +0.00055] | 0.262 |
| strong | val | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 510 | -0.00001 | [-0.00028, +0.00049] | [-0.00035, +0.00057] | 0.333 |
| strong | w2025only | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 254 | -0.00011 | [-0.00053, +0.00066] | [-0.00065, +0.00078] | 0.390 |
| strong | w202501 | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 400 | +0.00052 | [-0.00013, +0.00111] | [-0.00024, +0.00125] | 0.101 |
| strong | w202601 | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 146 | +0.00162 | [+0.00038, +0.00266] | [+0.00019, +0.00289] | 0.010 |
| strong | w202603 | catboost_yetirank_wf__ema_rank_s007 | catboost_yetirank_wf__ema_raw_s001 | 108 | +0.00191 | [+0.00018, +0.00320] | [-0.00004, +0.00350] | 0.030 |
| strong | fit | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 2249 | -0.00010 | [-0.00029, +0.00011] | [-0.00034, +0.00014] | 0.781 |
| strong | val | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 510 | -0.00015 | [-0.00038, +0.00021] | [-0.00044, +0.00026] | 0.649 |
| strong | w202501 | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 400 | +0.00022 | [-0.00025, +0.00062] | [-0.00034, +0.00072] | 0.257 |
| strong | w202601 | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 146 | +0.00046 | [-0.00041, +0.00086] | [-0.00053, +0.00098] | 0.266 |
| strong | w202603 | equal_rank_wf__ema_rank_s002 | equal_rank_fit | 108 | +0.00041 | [-0.00064, +0.00106] | [-0.00082, +0.00121] | 0.339 |
| strong | fit | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 2249 | -0.00008 | [-0.00019, +0.00003] | [-0.00021, +0.00005] | 0.892 |
| strong | val | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 510 | -0.00005 | [-0.00021, +0.00009] | [-0.00023, +0.00013] | 0.732 |
| strong | w2025only | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 254 | +0.00008 | [-0.00012, +0.00024] | [-0.00016, +0.00027] | 0.284 |
| strong | w202501 | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 400 | -0.00004 | [-0.00020, +0.00013] | [-0.00024, +0.00015] | 0.639 |
| strong | w202601 | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 146 | -0.00024 | [-0.00059, -0.00002] | [-0.00064, +0.00000] | 0.974 |
| strong | w202603 | ic_blend_wf__ema_rank_s002 | ic_blend_wf__ema_raw_s001 | 108 | -0.00030 | [-0.00077, -0.00003] | [-0.00084, +0.00000] | 0.973 |
| strong | fit | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 2249 | +0.00006 | [-0.00006, +0.00020] | [-0.00008, +0.00023] | 0.212 |
| strong | val | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 510 | -0.00001 | [-0.00015, +0.00014] | [-0.00018, +0.00017] | 0.538 |
| strong | w2025only | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 254 | -0.00007 | [-0.00025, +0.00007] | [-0.00028, +0.00011] | 0.848 |
| strong | w202501 | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 400 | -0.00009 | [-0.00027, +0.00005] | [-0.00030, +0.00008] | 0.870 |
| strong | w202601 | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 146 | -0.00011 | [-0.00049, +0.00021] | [-0.00055, +0.00025] | 0.727 |
| strong | w202603 | equal_rank_wf__ema_raw_s002 | equal_rank_wf__ema_rank_s002 | 108 | -0.00020 | [-0.00063, +0.00020] | [-0.00070, +0.00026] | 0.766 |
| strong | fit | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 2249 | +0.00014 | [+0.00001, +0.00029] | [-0.00001, +0.00032] | 0.040 |
| strong | val | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 510 | -0.00005 | [-0.00017, +0.00006] | [-0.00019, +0.00009] | 0.783 |
| strong | w2025only | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 254 | -0.00026 | [-0.00048, -0.00011] | [-0.00051, -0.00008] | 0.997 |
| strong | w202501 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 400 | -0.00024 | [-0.00041, -0.00001] | [-0.00045, +0.00003] | 0.961 |
| strong | w202601 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 146 | -0.00021 | [-0.00041, +0.00041] | [-0.00051, +0.00047] | 0.442 |
| strong | w202603 | ic_blend_wf__ema_raw_s002 | ic_blend_wf__ema_rank_s002 | 108 | -0.00003 | [-0.00043, +0.00061] | [-0.00055, +0.00068] | 0.274 |
| strong | fit | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 2249 | +0.00006 | [-0.00013, +0.00027] | [-0.00017, +0.00031] | 0.298 |
| strong | val | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 510 | -0.00014 | [-0.00042, +0.00012] | [-0.00048, +0.00017] | 0.792 |
| strong | w2025only | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 254 | +0.00008 | [-0.00020, +0.00045] | [-0.00026, +0.00051] | 0.283 |
| strong | w202501 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 400 | +0.00007 | [-0.00023, +0.00047] | [-0.00030, +0.00054] | 0.291 |
| strong | w202601 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 146 | +0.00005 | [-0.00059, +0.00100] | [-0.00075, +0.00114] | 0.320 |
| strong | w202603 | catboost_yetirank_wf__ema_raw_s007 | catboost_yetirank_wf__ema_rank_s007 | 108 | +0.00015 | [-0.00071, +0.00138] | [-0.00092, +0.00156] | 0.272 |
| strong | fit | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 2249 | +0.00010 | [-0.00011, +0.00030] | [-0.00015, +0.00033] | 0.234 |
| strong | val | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 510 | +0.00013 | [-0.00017, +0.00061] | [-0.00025, +0.00069] | 0.189 |
| strong | w2025only | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 254 | +0.00054 | [+0.00026, +0.00092] | [+0.00020, +0.00098] | 0.001 |
| strong | w202501 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 400 | +0.00061 | [+0.00018, +0.00099] | [+0.00011, +0.00107] | 0.008 |
| strong | w202601 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 146 | +0.00075 | [-0.00039, +0.00155] | [-0.00056, +0.00178] | 0.188 |
| strong | w202603 | dual_catboost_yetirank_wf__ema_raw_s007 | dual_catboost_yetirank_wf__ema_rank_s007 | 108 | +0.00128 | [+0.00023, +0.00220] | [+0.00010, +0.00242] | 0.013 |
| strong | fit | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 2249 | -0.00000 | [-0.00001, +0.00001] | [-0.00001, +0.00001] | 0.635 |
| strong | val | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 510 | +0.00000 | [+0.00000, +0.00000] | [+0.00000, +0.00000] | 1.000 |
| strong | w2025only | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 254 | +0.00006 | [+0.00000, +0.00017] | [+0.00000, +0.00019] | 0.113 |
| strong | w202501 | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 400 | +0.00004 | [+0.00000, +0.00011] | [+0.00000, +0.00012] | 0.135 |
| strong | w202601 | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 146 | +0.00000 | [+0.00000, +0.00000] | [+0.00000, +0.00000] | 1.000 |
| strong | w202603 | dual_catboost_yetirank_wf__ema_rank_s001 | dual_catboost_yetirank_wf__ema_raw_s001 | 108 | +0.00000 | [+0.00000, +0.00000] | [+0.00000, +0.00000] | 1.000 |

## Правило успеха (раздел 9 протокола)

Первичное сравнение: `dual_catboost_yetirank_wf__<impl>@S*` против `dual_catboost_yetirank_wf__<impl>@span1`, набор strong, окно w202501, контур net. Обе реализации со-первичны; гипотеза подтверждена, только если все пять пунктов выполнены у одной и той же реализации.

### Реализация ema_raw (S* = 7)

| условие | выполнено |
|---|---|
| mean_daily_diff>0 | да |
| ci95_low>0 | нет |
| turnover<=0.60x_unsmoothed | да |
| mdd<=unsmoothed+0.0pp | нет |
| base_sign>0 | нет |

Значения: mean_daily_diff=+0.00034748, ci90_low=-0.00032689, ci90_high=+0.00090937, ci95_low=-0.00046419, ci95_high=+0.0010097, p_le_zero=+0.1952, n_days=+400, turnover_smoothed=+127.23, turnover_unsmoothed=+297.05, turnover_ratio=+0.42832, max_drawdown_smoothed=+0.15369, max_drawdown_unsmoothed=+0.12349, base_mean_daily_diff=-0.00040713, base_span=+7

### Реализация ema_rank (S* = 7)

| условие | выполнено |
|---|---|
| mean_daily_diff>0 | нет |
| ci95_low>0 | нет |
| turnover<=0.60x_unsmoothed | да |
| mdd<=unsmoothed+0.0pp | нет |
| base_sign>0 | да |

Значения: mean_daily_diff=-0.00026659, ci90_low=-0.00089893, ci90_high=+0.00034848, ci95_low=-0.001001, ci95_high=+0.00047682, p_le_zero=+0.753, n_days=+400, turnover_smoothed=+133.82, turnover_unsmoothed=+297.05, turnover_ratio=+0.4505, max_drawdown_smoothed=+0.15497, max_drawdown_unsmoothed=+0.12349, base_mean_daily_diff=+0.00041448, base_span=+7

**Вердикт: гипотеза не подтверждена.**

Фигуры: `figs/fig_span_curve_<набор>_<impl>` — оборот и чистая доходность как функция span (описательно, по образцу Приложения C.1 Novy-Marx–Velikov, НЕ основание выбора); `figs/fig_primary_<impl>` — капитал и накопленная разность первичного сравнения.
