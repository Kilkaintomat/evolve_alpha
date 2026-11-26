# Paris Alpha baseline

ID: `paris-baseline`. Тип результата: стратегия с дневным pair-level сигналом
и портфельной оценкой. Режим upstream: `wf_calmar_ruonia`, без upside filter.

Сигнал: полосы вокруг rolling mean log-ratio, вход и выход через state machine;
walk-forward подбирает параметры, применяется RUONIA gate. Код:
[strategy.py](../reference/signal_functions/strategy.py), функции
`optimize_std_parameters_walkforward` и `generate_signals_std_optimized`.

Оценка: [Paris Alpha portfolio](../../../backtests/paris-alpha/README.md).
Исходные WF100/step30/performance50, costs и portfolio accounting сохраняются.
Демо-конфигурация — одна пара CHMF–NLMK, 2014–2015, 2 trials на окно; это проверка
запуска, не полный исходный портфель и не повторение прежних performance claims.

Запуск: `python scripts/af.py run paris-baseline` из корня.
Данные и параметры: [config](../../../experiments/demo/paris-baseline.json),
[контракт входов](../../../integrations/local-datasets/README.md).

Расширение без изменения reference: [entry-filter варианты](../variants/README.md).
Покрытие/обновление и performance: [локальное исследование](../../../docs/local-research.md).
