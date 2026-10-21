# evolve_alpha: поиск дневных альфа-факторов на акциях MOEX

LLM-эволюция пишет и улучшает код альфа-факторов, статистический отбор оставляет устойчивые,
книга Иры (лонг-шорт 10/10, помесячный отбор) показывает, что из них получается как стратегия.

Вся инструкция на одной странице: **[docs/RUNBOOK.md](docs/RUNBOOK.md)**.

Коротко:

```bash
uv venv .venv --python 3.12 && uv pip install -r requirements.lock.txt
cp .env.example .env            # ключ OpenRouter и прокси
make env                        # проверка окружения
make smoke                      # альфы стартового пула через фитнес, без LLM
scripts/run_alpha.sh --config configs/run.yaml --name 1 --dry-run
scripts/run_alpha.sh --config configs/run.yaml --name 1
```

Что где:

| Путь | Что это |
|---|---|
| `configs/run.yaml` | параметры прогона: эволюция, данные, книга фитнеса, вселенная |
| `configs/variants/finale.yaml` | параметры книги Иры, по которой считаются итоговые метрики |
| `scripts/run_alpha.sh` | запуск прогона: эволюция и вся обработка после неё |
| `scripts/reselect.sh` | повторный статотбор готового прогона с другими порогами |
| `scripts/stop_alpha.sh` | штатная остановка |
| `src/alpha_factors/` | задача для LLM: текст задачи, фитнес, контекст |
| `src/seed_pools/` | стартовые пулы альф |
| `data/panel_iss_last/` | дневная панель цен и объёмов |
| `experiments/exp_<N>/` | результаты прогона (создаётся при работе) |

`configs/canon/` объясняет, почему умолчания такие; ссылки на внутренние заметки в нём не
входят в эту поставку.
