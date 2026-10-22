# evolve_alpha

Поиск дневных и часовых альфа-факторов MOEX: **данные → сиды → бэктест → эволюция → допуск → портфель и отчёт**.
Итог — равновзвешенный лонг-шорт портфель: месячный отбор либо все допущенные сигналы.
Это исследовательский бэктест; подключения к брокеру нет.

## Первый запуск без LLM

Нужны **Python 3.12** и `uv`, macOS/Linux. Выполните из корня свежей копии проекта:

```bash
make install
make env
make demo
```

Ожидается `environment OK`, три `OK seed_…` и `DEMO OK: 3/3 seeds`.
Результат: **`experiments/demo/REPORT.md`** и `demo.png`. Данные синтетические;
проверяются установка, сигналы, оценка и график. LLM и Redis здесь не нужны.
[Установка без uv, ресурсы и необязательные зависимости](docs/installation.md).

## Две эпохи на реальных дневных данных

Нужны `redis-server` и настроенный доступ к LLM. Сервис модели заменяется через
отдельный [адаптер](docs/llm.md), движок для этого менять не нужно.

```bash
make prepare-data
cp .env.example .env
# заполните доступ к модели по docs/llm.md
make env-evolution
scripts/run_alpha.sh --config configs/runtime_smoke.yaml --name 1001 --epochs 2 --dags 2 --parallel 2
```

Этот конфиг использует три сида. `configs/run.yaml` — обычный поиск со стартовым пулом
448 сидов, который существенно дольше. Офлайн-демо не запускает статистический допуск.
Номер `1001` должен быть свободен. Результаты и **`REPORT.md`** — в `experiments/exp_1001/`.
Два завершённых серверных примера: [референсы](experiments/references/README.md).

| Флаг | Значение |
|---|---|
| `--config FILE` | настройки YAML; явно заданные CLI-флаги имеют приоритет |
| `--name N` | уникальный номер эксперимента |
| `--epochs N` | общий порог остановки поиска, включая продолжение |
| `--dags N` | одновременно оцениваемые графы; увеличивает CPU/RAM |
| `--parallel N` | мутации одновременно в работе; это не число CPU |
| `--dry-run` | показать команды без выполнения расчёта |
| `--tmux` | фоновая сессия; по умолчанию запуск в текущем терминале |
| `--grid-mode seeds` | адаптировать и заморозить сетку по исходным сидам |
| `--cell-capacity 3` | хранить до трёх разных сигналов в ячейке; [правила сходства](docs/grid.md#несколько-кандидатов-в-ячейке) |

На Linux один CPU: `--cpus 1 --dags 1 --parallel 1`; несколько: `--cpus 4 --dags 2 --parallel 2`.
[Все флаги](docs/configuration.md#launch-flags) · `scripts/run_alpha.sh --help`.

Остановить с сохранением и продолжить с теми же параметрами:

```bash
scripts/stop_alpha.sh --name 1001 --shutdown --timeout 300
scripts/run_alpha.sh --config configs/runtime_smoke.yaml --name 1001 --epochs 4 --dags 2 --parallel 2 --resume
```

[Контрольные точки, random seed и ограничения воспроизводимости](docs/reproducibility.md).
По умолчанию воскресные сделки выключены; PnL открытых позиций сохраняется.

## Что менять под свою задачу

| Задача | Инструкция |
|---|---|
| Заменить сиды | [Создать отдельный пул → проверить → выбрать в запуске](docs/seeds.md#как-заменить-стартовые-сиды-своими) |
| Подключить CSV/Parquet | [Импорт в новый каталог с готовым run.yaml](docs/data.md#user-data-import) |
| Написать свою оценку | [Python-функция и --objective-file](docs/objectives.md) |
| Изменить статтесты или пороги допуска | [Проверки, пресеты и повторный отбор](docs/statistical_tests.md) |
| Изменить эволюцию / сетку | [Параметры](docs/configuration.md), [адаптация сетки](docs/grid.md) |
| Подключить свой API модели | [Контракт заменяемого LLM-транспорта](docs/llm.md) |
| Часовые данные / NHF | [Готовые конфиги и make hourly-demo](docs/hourly.md) |
| Издержки / календарь | [Комиссии, спред, заём, net/gross](docs/costs_and_plots.md), [воскресенье](docs/runtime.md) |
| Разобраться в результате | [Как торгуем, k, метрики и сборка портфеля](docs/trading.md), [графики](docs/results.md) |
| Перестроить графики | `make plots EXP=1001 FORCE=1` |
| Устранить ошибку | [Диагностика](docs/troubleshooting.md) |

## Папки

| Путь | Назначение |
|---|---|
| `src/gigaevo_core/` | поставляемый движок |
| `src/alpha_runtime/`, `src/alpha_pipeline/` | адаптер LLM, запуск и выполнение альф |
| `src/alpha_factors/`, `src/foundation/` | постановка задачи, данные, оценка и проверки |
| `src/factor_research/`, `src/factor_portfolio/` | статистика и торговые модели |
| `src/seed_pools/examples/`, `src/seed_pools/user/` | примеры и пользовательские сиды |
| `configs/`, `configs/variants/finale.yaml` | эволюция и итоговый портфель |
| `data/panel_iss_last/` → `data/panel_ready_v2/` | поставляемый источник → подготовленная панель |
| `data/user/`, `experiments/exp_*/` | пользовательские данные и новые результаты; вне Git |
| `experiments/references/`, `experiments/cutout/` | два референса и служебные разбиения train |
| `scripts/`, `docs/`, `tests/` | команды, документация, проверки |

[Рабочий цикл](docs/RUNBOOK.md) · [Модули и исследовательское наследие](docs/architecture.md)
· [Проверка соответствия плану](docs/readiness.md).
