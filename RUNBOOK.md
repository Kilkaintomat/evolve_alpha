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
| Статтесты (headline) | `run_stage2.py --gates paper_strict` — буквальная Таблица 4: NW t≥3.0, DSR≥0.95 (n_trials = все программы прогона), ADF pass-frac≥0.5, autocorr≥0.8, без мягкого фолбэка |
| Статтесты (exploratory) | `--gates research_relaxed` допускается ТОЛЬКО как отдельный, явно помеченный отчёт; в зачёт не идёт |
| Отбор чемпиона | `run_stage3.py --combiner auto --book long_short`: корр-гейт 0.90, кап библиотеки 100, гонка сетки комбайнеров исключительно на VAL 2020-2023 |
| Отложенная выборка | 2024-01-01 → конец данных; вскрывается ОДИН раз финальным stage3; до того — только `--skip-holdout` |
| Публикуемые числа | карточка п.7 (PnL/Sharpe/Calmar/MDD/Sortino) research и holdout, обе оценки close/vwap, свип комиссий 3/10/30 бп, ёмкость, PBO, полный `stage2_report.md` |

## Критерии успеха (заранее)

1. Библиотека paper_strict ≥ 5 взаимно независимых факторов (корр < 0.9) — иначе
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
env PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --exp 6 --gates paper_strict
env PYTHONPATH=src .venv/bin/python scripts/run_stage3.py --exp 6 --combiner auto --book long_short
```
