# Шаблоны

| Шаблон | Когда использовать |
|---|---|
| [research-project/](research-project/README.md) | Начать отдельное исследование |
| [data-query/trades.sql](data-query/trades.sql) | Запрос к ClickHouse с [примером параметров](data-query/parameters.example.json) |
| [dataset-card.md](dataset-card.md) | Указать, какие данные доступны и что означают поля |
| [run-record.json](run-record.json) | Записать версии кода и данных, настройки и результат прогона |
| [evolution-pool.json](evolution-pool.json) | Описать состав [пула родителей GigaEvo](../integrations/gigaevo/README.md), происхождение и условия оценки |
| [execution-plan.md](execution-plan.md) | Составить план работы и определить критерии приёмки |
| [decision.md](decision.md) | Зафиксировать принятое архитектурное решение |
| [Stop loss, take profit и trailing stop](../components/risk/README.md) | Закрыть корзину по порогу убытка, прибыли или отката от наиболее выгодной для позиции цены закрытия |

У шаблонов свои версии. Поля с `null` или `TODO` предстоит заполнить или согласовать до запуска.

После выбора задачи добавьте в шаблон исследования исходную стратегию, тесты и версию бэктестера.
