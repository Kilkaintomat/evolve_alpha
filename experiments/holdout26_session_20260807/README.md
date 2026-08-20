# Свипы k,n книг B1/B2 и гонка комбайнеров, сессия 2026-08-07

## Задание

1. Графики сравнения вариантов top-k / drop-n портфелей B1 и B2
   кроссекциональной альфы: эксперименты exp_22/23/24 и два бенчмарка,
   alpha158 (158 факторов Qlib) и alpha_448 (объединённый пул сидов
   src/seed_pools/alpha_448). Окна: train+val+test (full), val, test и два
   окна 2026 года. Сигнал везде один: композит равных центрированных рангов
   (П-21).
2. Гонка комбайнеров из docs/ml_methods_onepage.pdf на VAL при лучшей по val
   паре (k, n_drop) каждой книги; из рекуррентных оставлен только alstm.
3. Ревизия каузальности (в ходе сессии): знаки факторов берутся только
   с FIT 2014-2022. Конвенция знаков с VAL удалена из кода и из всех графиков
   этой папки как look-ahead; методология: по val выбираются лучшая пара
   (k, n_drop) и лучший комбайнер, оценка на TEST и окнах 2026.

## Конвенции (решения заказчика в этой сессии)

- test = w202501: на панели data/panel_holdout_202603_202607 обе выборки
  это 2025-01-01..2026-07-31, отдельного окна test нет. Итоговые 5 окон:
  full (2014-01-01..2026-07-31), val (2023-2024), w202501 (= test),
  w202601, w202603.
- Знаки факторов: sign(rank_icir) на FIT 2014-2022 (билдер
  scripts/pool_composites_fit.py, контур sweep_fit). Знаки с VAL удалены:
  арм equal_rank исключён из гонки (scripts/holdout26_combiners_val.py),
  пара (k, n_drop) выбирается по val из sweep_fit.
- Комиссия 3 бп на сторону, исполнение close t+1; B1 long-only
  top-k/drop-n, B2 бета-нейтральная (k имён на каждую ногу).
- Оговорка контура fit: на окне full сегмент 2014-2022 совпадает с окном
  расчёта знаков (in-sample по построению); val и test каузальны.

## Содержимое

- `report.pdf` - отчёт сессии (источник docs/holdout26_session_src,
  сборка tectonic): карта результатов, свипы обеих книг, гонка
  комбайнеров, цена val-знаков, сравнение пулов с эволюцией.
- `report_b1_vs_b2.pdf` - отчёт 2026-08-10 (источник
  docs/holdout26_b1b2_src): сравнение книг B1 и B2 по пяти окнам на
  фиксированной паре k=10/drop-1, риск и разложение B2 на ноги, выбор
  пары по val; фигуры scripts/holdout26_b1b2_figs.py, таблицы
  scripts/holdout26_b1b2_tables.py.
- `b1_figs/` - фигуры свипа B1 на знаках FIT (копия
  experiments/holdout26_b1/sweep_fit/figs):
  - `sweep_heatmap_ext.pdf` - PnL по k x n_drop, 5 сетов x 5 окон;
  - `period_equity_<окно>.pdf` (+ `k5n1_`, `k4n1_`) - пять сетов и
    бенчмарки MCFTRR/IMOEX/RUONIA при фиксированной паре;
  - `sweep_equity_<сет>_<w202501|full>.pdf` - все комбинации одного сета;
  - `kscan_<окно>.pdf` - малые портфели k=1..5;
  - `sweep_heatmap.pdf` - легаси-решётка (3 эксп x 3 окна).
- `b2_figs/` - то же для B2, плюс `beta_heatmap_ext.pdf` (реализованная
  бета). Легаси-решёток нет: fit-контур не считался для exp_26/27.
- `combiners_val/` - гонка комбайнеров на VAL при val-лучшей паре из
  fit-свипов: `summary.md` (таблицы обеих книг), `summary.json`,
  `figs/combiners_val_b{1,2}.pdf`. Армы: equal_rank_fit (без обучения),
  ic_blend, ridge, elasticnet, lightgbm, xgboost, logreg, lambdarank,
  alstm.

## Источники данных (не копии, живые каталоги)

- Fit-свипы: `experiments/holdout26_b{1,2}/sweep_fit/<set>/{equity_<win>.csv,
  metrics.json}`, бенчмарки `sweep_fit/benchmarks_<win>.{csv,json}`.
  Скрипты: `scripts/holdout26_b{1,2}_sweep.py --signs fit`, фигуры
  `experiments/holdout26_b{1,2}/sweep/make_figs_sweep.py` с
  `HO26_SWEEP_DIR=.../sweep_fit`.
- Fit-композиты: `experiments/holdout26_pools/composite_p21fit_a{448,158}.parquet`,
  `signs_fit.json`; для экспериментов `sweep_fit/exp_NN/composite_p21fit.parquet`.
  Билдер: `scripts/pool_composites_fit.py`.
- Комбайнеры: `experiments/holdout26_combiners/<set>/<arm>__val.json` +
  дневные ряды. Скрипты: `scripts/holdout26_combiners_val.py`,
  сводка и фигуры `scripts/holdout26_combiners_summary.py`.
- Таблицы отчёта: `scripts/holdout26_session_tables.py` ->
  `docs/holdout26_session_src/gen/tab_*.tex`.
- Val-знаковый контур (`sweep/`, без `_fit`) оставлен на диске только как
  история для таблицы цены знаков; в графики и выводы не входит.

## Главные результаты (знаки FIT, выбор по val)

- B1, val-лучшие пары на TEST 01.25-07.26: exp_22 (k5 drop5) +15.6%,
  exp_23 +5.4%, exp_24 -3.0% против alpha158 -18.6% и alpha_448 -7.2%;
  рынок MCFTRR -10.7%, RUONIA +31.5%.
- B2: выбор по val тянет к k=2 и на TEST даёт -1.0..+4.1%; широкая
  k10 drop1 у тех же экспериментов +11.2..+15.6%. Реализованная бета на
  кризисных окнах 2026 уходит до -0.4 (ex-post, у всех сетов).
- Гонка комбайнеров: equal_rank_fit выигрывает большинство связок по val;
  стабильного обучаемого победителя нет (детали в combiners_val/summary.md).
- Цена val-знаков: на full у alpha158 B1 k10n1 +1957.5% -> +1308.5%
  (разница 649 пп), на val у пулов десятки пп; TEST каузален у обеих
  конвенций.
- Ответ на вопрос «почему эволюция хуже пулов»: на каузальных окнах не
  хуже, а лучше; прежнее впечатление держалось на val-знаках и in-sample
  сегменте full.
