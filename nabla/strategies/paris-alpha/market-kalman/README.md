# Paris Alpha AIRI 370544bf

ID: `paris-market-kalman`. Тип результата: стратегия с pair-level сигналом
`wf_giga_evo_370544bf`, обёрнутым в исходный Paris Alpha walk-forward и портфель.
Выбрана пользователем как ранее лучший вариант AIRI; здесь новый рейтинг не строился.

Log-ratio очищается от широкого рынка через rolling beta; Kalman оценивает
двигающийся центр остатка; стандартизованное отклонение управляет входами/выходами.
Код: [giga_evo_local_walkforward.py](../reference/signal_functions/giga_evo_local_walkforward.py),
функции `_generate_370544bf_signal`, `_kalman_spread` и WF-обёртки.

Поле upstream называется `giga_imoex`, но текущий loader читает `mcftrr.xlsx`.
Поэтому «очистка от IMOEX» — не точное имя используемого ряда: в поставленном
контракте это MCFTRR. Сохраняем текущую реализацию Paris Alpha, не подменяем её
более поздним standalone SimOps reference с другими warm-up/execution правилами.

Запуск: `python scripts/af.py run paris-market-kalman`.
[Config](../../../experiments/demo/paris-market-kalman.json),
[evaluator](../../../backtests/paris-alpha/README.md),
[входные данные](../../../integrations/local-datasets/README.md).

Upstream сохраняет warm-up строки иначе, чем baseline: фактические интервалы
портфельного результата могут различаться. Текущие smoke-графики не являются
честным сравнительным leaderboard. Перед сравнением нужны единый оценочный
период, бюджет подбора и согласованное состояние капитала.
