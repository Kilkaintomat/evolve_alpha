# Карта переиспользования

Наблюдение по локальным репозиториям: 2026-11-09. Наличие файлов не подтверждает
актуальный deployment. Исходники не копировались и соседние репозитории не менялись.

| Источник | Что изучено | Что пригодится | Ограничение |
|---|---|---|---|
| `infrastructure_knowledge` | AGENTS, README, архитектура, projects/index, alpha_research, data_catalog/index | Метаданные, покрытие, schema, provenance, evidence labels | Локальный каталог, не сервис и не доказательство live access |
| [simops-harness](https://github.com/feD0s/simops-harness) | AGENTS, README, source-status, acceptance | Исходники и объяснения continuous, DPT, alpha/features, data utilities, paper | Справочник; модели различаются и имеют известные ограничения |
| `alpha_research` | AGENTS, README/onboarding, research packet spec | Отделение factor от labels/evaluator, leakage checks, воспроизводимый пакет | Factor-first проект; не универсальная готовая стратегия/платформа |
| `evolve_strategies` | AGENTS, архитектура | Существующие GigaEvo candidate/evaluator boundaries, архив и workflow | Несколько разных backends; не смешивать их execution |
| Candle checkout evolve_strategies | AGENTS, CANDLE_BACKTEST_MINIMAL, callbacks/WF/seed paths; чат «Бэктест пары минутки» | baseline n60, WF240/20, пять семейств, risk_fn | Приближение по свечам, отдельная проверка против Continuous |

## Версии прочитанного

- `infrastructure_knowledge`: HEAD `80aa7f8342a5608538427bf7d88b0a537dbad2c9`;
  рабочее дерево содержит изменения, включая README/projects. Прочитан working tree,
  поэтому один HEAD не воспроизводит весь просмотренный контекст.
- `simops-harness`: HEAD `c196181510152a2836b94c574c73ba1d65ab5b9c`;
  рабочее дерево при проверке чистое.
- `alpha_research`: HEAD `3cc927cbf827299c25ef21051b10d02cb883bf84`;
  изучение документации не является квалификацией исполняемого кода этой версии.
- Candle checkout: HEAD `ac1b7ada7c03c89acc7073355ffdc88ab36ddd81`,
  ветка `codex/candle-minimal-main`, рабочее дерево чистое при чтении.
  Upstream из его документации: `iani-kuli/evolve_strategies`.
  Входы: `docs/CANDLE_BACKTEST_MINIMAL.md`, `src/seed_pools/candles_five/baseline.py`,
  `src/alpha_pairs_candles/walk_forward.py`, `callbacks.py`, `execution.py`.
  На дату первичного чтения перенос не выполнялся; последующий перенос/запуски
  описаны в [проверках бэктестов](backtest-verification.md).

## Предпочтительный способ подключения

Дополнение от 2026-11-13: [quant_main](quant-main-review.md) содержит SDK MDH gRPC,
примеры ClickHouse и загрузчики минутных баров. Изучен предоставленный архив,
не рабочий deployment. Теперь реализованы [локальные коннекторы](../../integrations/market-data/README.md);
их офлайн/localhost проверки не означают выполненный тест подключения к рабочим источникам.

Дополнение от 2026-11-13: архив datakb включён как [каталог знаний](../data-catalog/README.md),
без исходных адресов/контактов и сырых данных. [Разбор и provenance](datakb-review.md)
связывают карточки, 52 таблицы Cbonds, перечень методов RuData и прежнюю базу инфраструктуры.

Сначала ссылки на канонический источник и локальная карта расположения
через [config](../../config/README.md). Без автоматического копирования и submodules.
Для поставки коллегам отдельно выбрать: доступ к upstream, проверенный export
или пакет. Для экспорта нужны revision, перечень файлов, provenance и ограничения.

Для SimOps прежде адаптации выбрать конкретную модель и временные semantics.
Continuous 1.13, DPT и paper 1.18 не взаимозаменяемы. В source-status перечислены,
например, future-CA risk continuous и ограничения borrow/margin/capacity DPT;
не превращать эти исходники в «проверенный универсальный evaluator».

Каталог инфраструктуры хранит и чувствительные схемы/адреса. В harness переносится
только нужная пользователю разрешённая выжимка; полный каталог автоматически
не публикуется. Локальные пути задаются пользователем, не зашиваются в skills.
