# Карта модулей

Основной вход — `scripts/run_alpha.sh --config …`. Он подготавливает контракт,
создаёт Redis, запускает неизменённый `src/gigaevo_core/run.py` через обёртку
`scripts/run_engine.py` (random state), затем `scripts/postrun_alpha.sh`.

| Слой | Основные файлы | Ответственность |
|---|---|---|
| Настройки | `scripts/run_config.py`, `configs/run.yaml` | типы, диапазоны, периоды; отображение YAML в эффективные параметры |
| Сетка | `foundation/seed_grid.py`, `behavior_axes.py` | калибровка по train, группировка похожих сидов, неизменный grid.json |
| Несколько кандидатов в ячейке | `alpha_runtime/cell_archive.py` | отбор различных train-сигналов, хранение всех мест и контроль продолжения |
| Воспроизводимость | `alpha_runtime/reproducibility.py`, `scripts/run_engine.py` | версии окружения, random seed/state, паспорт контрольной точки |
| Доступ к модели | `src/alpha_runtime/llm.py`, `scripts/check_llm.py` | адаптер LLM и отдельная проверка доступа |
| Загрузка | `foundation/panel_loader.py`, `data_schema.py`, `splits.py` | контракт данных, границы, защита holdout |
| Универсум | `foundation/universe.py` | доступные бумаги и ограничения ликвидности |
| Задача | `alpha_factors/context.py`, `task_description.txt`, `validate.py`, `metrics.yaml` | вход LLM, данные, оценка и описание метрик |
| Исполнение | `alpha_pipeline/builder.py`, `prefix_stage.py` | DAG выполнения и повтор на префиксе |
| Поиск | `gigaevo_core/gigaevo/evolution/`, `memory/` | мутации, архив MAP-Elites, история |
| Допуск | `scripts/run_stage2.py`, `factor_research/pool.py`, `gate_registry.py` | статистические тесты и причины отказа |
| Портфель | `factor_portfolio/topk_sim.py`, `beta_neutral.py`, `scripts/stage_finale.py` | B1, B2 и итоговая смесь |
| Результаты | `build_experiment.py`, `refresh_plots.py`, `report_run.py` | экспорт, графики, краткий отчёт |

Собственные сиды живут в `src/seed_pools/user/`, данные — в отдельном `data/<name>/`,
настройки — в `configs/`. Сгенерированные контракт `src/alpha_factors_run/exp<N>/`,
результаты `experiments/exp_<N>/`, Redis runtime и локальное окружение не коммитятся.

## Исторические компоненты

`src/alpha_factors/initial_programs/` — прежний пул; текущий smoke выбирает пул из конфига.
`factor_portfolio/tz_sim.py`, `backtest.py`, `dual_rank.py`, `nn_combiner.py` и исследовательские
скрипты оставлены для воспроизводимости старых результатов. Их торговые допущения отличаются
от итогового портфеля; [trading.md](trading.md) описывает различия.

Makefile содержит только существующие команды основного пути. Старые цели сборки через
отсутствующие `fetch_ohlcv.py`/`build_panel.py` и привязанные к старым экспериментам аудиты
убраны из пользовательского запуска. Hydra-конфиги других задач движка не используются
`run_alpha.sh`. Их наличие не означает готового альтернативного запуска из этой поставки.

`requirements.runtime.lock.txt` — проверяемый CPU-контур. Полный исторический lock и
опциональные embedding/GPU-реализации движка сохранены; они подгружаются только при выборе
соответствующего backend. Случайное наличие таких модулей не должно ломать обычный запуск.
