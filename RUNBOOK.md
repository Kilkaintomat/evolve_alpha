# RUNBOOK: зачётный прогон exp_6 «fresh locked run»

Записано 2026-07-02, ДО старта прогона. Протокол не пересматривается после того, как
отложенная выборка вскрыта; результат публикуется каким вышел.

## Предрегистрация

| параметр | значение (зафиксировано) |
|---|---|
| Эволюция | 100 поколений, gemini-3-flash-preview, 20 параллельных DAG, 20 in-flight, 20 мутаций/поколение |
| Фитнес петли | `ALPHA_FITNESS_METRIC=calmar` (Calmar ТЗ walk-forward на TRAIN 2014-2019) |
| Книга петли | `ALPHA_BOOK=long_short` (ТЗ п.10 «стратегия шорты»: топ-K лонг + низ-K шорт, доллар-нейтрально, перенос шорта RUONIA+2%, полный дивиденд с шорта) |
| Сиды | 54 из `src/alpha_factors/initial_programs/` на коммите запуска |
| Статтесты (headline) | `run_stage2.py --gates paper_strict --book long_short` на **V1 2020-2022**: NW t≥3.0 (лаги с полом Эндрюса), DSR≥0.95 на V1-серии с n = числу корр-кластеров, IC-стабильность (знак годовых IC ≥ 3/3 + скользящие 63-баровые ≥ 0.55; ADF — диагностика, из допуска исключён), autocorr≥0.8, трипваеры ICIR≤0.6 / mean-IC≤0.10, PBO<0.5 по кластерным медоидам как гейт, БЕЗ фолбэка (`--allow-fallback` не задаётся; 0 допущенных = стоп и отчёт) |
| Статтесты (exploratory) | `--gates research_relaxed` (t≥2 + FDR q=0.10) допускается ТОЛЬКО как отдельный, явно помеченный отчёт; в зачёт не идёт |
| Отбор чемпиона | `run_stage3.py --combiner auto --book long_short`: корреляционная кластеризация V1-серий на 0.70 (представитель кластера — по NW t), гонка «дефолт+маржа» на **V2 2023**: дефолт ic_blend; претенденты ridge_a1.0 и lgbm_7l; замена только при превышении на ≥1 SE парной дневной разницы (циркулярный блочный бутстрап, блок 21, B=2000) И не-хуже на V1 |
| Отложенная выборка | 2024-01-01 → конец данных; вскрывается ОДИН раз финальным stage3; до того — только `--skip-holdout` |
| Публикуемые числа | карточка п.7 (PnL/Sharpe/Calmar/MDD/Sortino) research и holdout, обе оценки close/vwap, свип комиссий 3/10/30 бп, ёмкость, PBO, полный `stage2_report.md` |

## Поправка к предрегистрации (2026-07-02, ДО старта)

По итогам внешнего ревью и внутреннего аудита, до первого запуска exp_6 внесены и
зарегистрированы отступления от отчёта _2 (ТЗ.txt не затронуто): (1) сплит VAL на
V1 2020-2022 (гейты+библиотека) / V2 2023 (гонка комбайнеров) против тройного
переиспользования; (2) ADF заменён IC-стабильностью в допуске (ADF анти-отбирал
персистентные факторы, эмпирика exp_3); (3) DSR считается на V1-серии отбора с
множественностью = числу корреляционных кластеров и дисперсией Sharpe по всем
кандидатам; (4) серии сравнения book-aware (LS — сырые, long — за вычетом realized
beta); (5) библиотека — кластеризация 0.70 вместо жадного гейта; (6) гонка комбайнеров
сокращена до 3 с правилом «дефолт+маржа»; (7) единая сетка тюнера {10,20,30}×{1%} для
всех книг, скоринг val-окна по PnL (Calmar — тай-брейк), гистерезис переключения 0.5 SE;
(8) FDR q=0.10 в relaxed-режиме; (9) task_description приведён к фактической LS-оценке.
Промпт-правки выполнены до запуска; сиды/движок/оси не менялись.

## Поправка к предрегистрации №10 (2026-07-03, ДО вскрытия холдаутов exp_6/exp_7)

Кросс-партиционная консистентность fit↔V1 (мотивация: exp_7 269a3a21 — V1 t_NW 4.27
при fit-PnL −56%; вся батарея гейтов жила в V1 и не видела убыточный fit-период).
Два уровня, оба реализованы в `run_stage2.py` до этой записи:

* **Уровень 1 (гейт в обоих режимах)**: `fit_consistency_gate` — Calmar архивной
  fit-карты (TRAIN 2014-2019) должен быть > 0 (`--fit-calmar-min`, default 0.0).
  Требуется только «не терял», НЕ сила: симметричное требование силы анти-отобрало бы
  честные факторы, растущие в силу со временем (aed26383: fit Calmar +0.16, преждевр.
  холдаут +45.7%), — урок ADF. Для evolved-кандидатов fit-карта была целью фитнеса,
  гейт для них biased-easy by construction; он целится ровно в наблюдаемую дыру —
  архивные сиды, сильные только в режиме V1. Кандидаты без fit-карты — fail closed
  (`-inf` отключает для старых архивов).
* **Уровень 2 (гейт ТОЛЬКО в paper_strict, диагностика в relaxed)**:
  `cross_span_ic_stability` — дневные IC-серии fit и V1 склеиваются (2014-2022,
  9 лет), знак ЯКОРИТСЯ на V1-направление допуска; доля лет с этим знаком
  ≥ 0.6 (`--full-span-year-frac`) И доля положительных скользящих-63 средних ≥ 0.55;
  pooled NW t по склейке — диагностика (`ic_tstat_nw_full`). IC, не книга: уровень 2
  свободен от режима монетизации, которым загрязнён уровень-1 Calmar.

Ожидаемый эффект на срезе 07-03 (до пересчёта): exp_8 admitted 3 → 3 (без изменений),
exp_7 admitted 1 → 0 (пул и так PBO FAIL 0.505). Тесты: TestFitConsistencyGate,
TestCrossSpanICStability в tests/test_selection_2026_07b.py.

## Критерии успеха (заранее)

1. Библиотека paper_strict ≥ 3 кластерных представителей (кластеризация 0.70) — иначе
   прогон объявляется «разведочным», результат публикуется с этой пометкой.
2. Чемпион LS на холдауте: Sharpe над RUONIA > 0 — минимальная планка монетизации.
3. Сравнение с бейзлайнами: чемпион против лучшего сида на холдауте и против
   equal-weight — обе дельты в отчёт, включая отрицательные.

## Санитарные правила

* Никаких правок кода/порогов/сетки между вскрытием холдаута и публикацией.
* Все касания 2024+ логируются в `experiments/exp_6/REPORT.md` (даже случайные).
* Если прогон падает и перезапускается — это фиксируется; повторное вскрытие
  холдаута из-за инфраструктурного бага помечает результат как «second touch».
* Ключ OpenRouter и Redis (:6390, db16) выделяются прогону монопольно.

## Команды (копировать буквально)

```bash
# 1) эволюция
nohup env PYTHONPATH=src ALPHA_REDIS_PORT=6390 ALPHA_REDIS_DB=16 \
  ALPHA_FITNESS_METRIC=calmar ALPHA_BOOK=long_short \
  .venv/bin/python src/gigaevo_core/run.py problem.name=alpha_factors \
  problem.dir=$PWD/src/alpha_factors experiment=alpha_factors \
  max_generations=100 redis.port=6390 redis.db=16 \
  experiment_name=alpha_factors_exp6_ls_locked \
  max_concurrent_dags=20 engine_config.max_in_flight=20 \
  max_mutations_per_generation=20 > experiments/logs/exp_6_run.log 2>&1 &

# 2) после завершения: архив + статтесты (оба режима) + чемпион
env PYTHONPATH=src ALPHA_REDIS_PORT=6390 .venv/bin/python scripts/build_experiment.py --exp 6 --redis-db 16
env PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --exp 6 --gates paper_strict --book long_short
env PYTHONPATH=src .venv/bin/python scripts/run_stage3.py --exp 6 --combiner auto --book long_short
```

- 2026-07-10: ОДНОКРАТНОЕ ВСКРЫТИЕ ХОЛДАУТА 2024+ для exp_11 и exp_12 (стадия тестирования по команде пользователя): scripts/run_stage3.py без --skip-holdout, логи experiments/logs/exp_{11,12}_holdout_unlock.log, итоги experiments/exp_{11,12}/champion/test_metrics.json. exp_11: holdout[close] PnL +48.4%, Calmar +1.50, LS-alpha Sharpe +1.29, vs_cash -0.09. exp_12: +42.9%, Calmar +1.79, LS-alpha +0.79, vs_cash -0.61. Дальнейшие правки порогов/кода до публикации не выполнять.

- 2026-07-10 (позже): СМЕНА КОНВЕНЦИИ ФОНДИРОВАНИЯ по решению пользователя: пересчёт карточек exp_11/12 в конвенции evolve_strategies (кэш под RUONIA-2%, займ бумаг для шорта бесплатный: ALPHA_RUONIA_HAIRCUT=2 ALPHA_BORROW_SPREAD=0) вместо консервативной (полная RUONIA на кэш, шорт RUONIA+2%). Прежние карточки сохранены в experiments/exp_{11,12}/champion/conservative_convention/. Пересчёт по уже вскрытым данным, новых данных не раскрывает.

- 2026-07-13: exp_13 ЗАПУЩЕН (22:31 MSK): контур exp_12 (martin, gemini-3.5-flash, 50 эпох, tail-signal LS, db13 :6391), но IC-таргет = доходность сверх RUONIA (новый флаг ALPHA_TARGET_MODE=ruonia_excess, дефолт market ничего не меняет; foundation/market_series.ic_target). Задание: src/alpha_factors_exp13/task_description.txt (цель — обогнать кэш; FITNESS-секция переписана под martin). Лончер scripts/launch_exp13.sh, постран stage2/3 со --skip-holdout и тем же ALPHA_TARGET_MODE. Кредиты OpenRouter на старте ~$115.

- 2026-07-14: ОДНОКРАТНОЕ ВСКРЫТИЕ ХОЛДАУТА 2024+ для exp_13 (по запросу пользователя: график и таблица с тестом). run_stage3 без --skip-holdout, конвенция фондирования парного контура (как в итоговых карточках exp_11/12), ALPHA_TARGET_MODE=ruonia_excess.

- 2026-07-14: exp_14 ЗАПУЩЕН (01:10 MSK): LONG-ONLY контур — верхние 5% рейтинга в лонг (equal-weight, кап 20%, фактически 2-3 бумаги ~60% капитала), остальное в кэш под RUONIA, доход = рынок + отбор. Новые ручки: ALPHA_OVERLAY_SIDE=long (validate: _signal_weights_long + _overlay_net_long — martin по long-only книге с кэш-ногой), ALPHA_WEIGHTS=signal_long (tz_sim: target_weights_signal_long; схема signal НЕ тронута, контракт доллар-нейтральности сохранён). Фитнес martin, таргет ruonia_excess, gemini-3.5-flash, 50 эпох, db14 :6391, problem.dir=src/alpha_factors_exp14. Смоук сида #5: fitness 9.26, WF Sharpe 1.85. Кредиты на старте ~$204.

- 2026-07-14: ОДНОКРАТНОЕ ВСКРЫТИЕ ХОЛДАУТА 2024+ для exp_14 (по запросу пользователя: графики и таблицы с тестом). run_stage3 без --skip-holdout, long-only книга signal_long 5%, конвенция ТЗ (полная RUONIA на кэш, без haircut: шорта в книге нет). ВНИМАНИЕ: stage2 PBO пула 0.529 FAIL — тест читать с этой поправкой.
