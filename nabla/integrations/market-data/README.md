# Локальная загрузка данных из harness

[Запросы по задаче кванта — фьючерсы, опционы, FX, стаканы и другие источники](../../templates/data-query/quant/README.md).

[Полный MDH SDK для Python, каталог RPC и примеры дневных запросов](sdk/README.md) входят в этот клон.

Готовые рецепты — [сделки и OBVWAP для пары акций](pair-depth.md), [OBVWAP валюты и фьючерса](fx-futures-depth.md) и [открытый интерес фьючерса на момент решения](open-interest-asof.md).

Реализованы `af.py data fetch`, `data sql` и `data inspect`. Сделки и минутные свечи
доступны через MDH gRPC или прямой ClickHouse HTTP; SQL — через ClickHouse.
Результат — локальный датасет для гипотез, независимый от выбранной стратегии.

Проверено: нормализация/агрегация и ошибки; gRPC end-to-end с настоящими protobuf
quant_main и локальным тестовым mTLS-сервером. Подключения к рабочим сервисам и права
ClickHouse здесь не проверены. Серверный provider Alpha Factory и SQL над S3
ещё не реализованы. Подробности — [verification](../../docs/references/data-verification.md).

Перед выборкой прочитать [карточку данных](../../docs/data-catalog/README.md).
Datakb дополняет технический API семантикой: legacy-файлы могут содержать две
стороны сделки и другие units; РЕПО требует `price_repo` через SQL; каталоги
Cbonds/RuData не являются реализованными provider.

## Установка и профиль

Python 3.12, из корня harness:

```bash
.venv/bin/python -m pip install -r requirements-data.lock.txt ./integrations/market-data/sdk
test -e config/data.local.json || cp config/data.example.json config/data.local.json
```

Lock включает зависимости трёх стратегий. Для офлайн-установки подготовить wheels
под ОС/архитектуру рабочего места или использовать разрешённый внутренний mirror.
Не переносить macOS `.venv` на Linux/Windows.

Сертификаты можно оставить в каталоге рабочего SDK или положить в локальную
`config/certs/` (игнорируется Git). Для gRPC нужны CA и клиентская пара PEM;
закреплённая версия grpcio принимает незашифрованный PEM-ключ. Если выдан другой
тип ключа, используйте согласованный на рабочем месте способ подключения.
Endpoint можно задать через `host` в локальном профиле; значение переменной
`host_env` приоритетно. Логин и пароль ClickHouse читаются из среды.

В `config/data.local.json` заполнить только используемый профиль:

- `grpc`: для загрузки сделок и свечей хватит Git-клона, зависимостей из lock,
  CA, клиентского сертификата и ключа. Endpoint берётся из переменной
  `MDH_HOST` в формате `host:port` или из локального профиля. По умолчанию
  harness использует [схему GetTrades](protocol/get_trades.textproto) из клона.
  Если в профиле явно задан `sdk_root`, будет использован общий stub
  из `mdh_sdk_py/generated/` указанной копии quant_main. Чтобы выбрать
  встроенную схему в прежнем профиле, удалите поле `sdk_root`.
- `clickhouse`: host/user/password берутся из переменных
  `CLICKHOUSE_CLOUD_HOSTNAME`, `CLICKHOUSE_CLOUD_USER`, `CLICKHOUSE_CLOUD_PASSWORD`.
  Имена переменных настраиваются через `*_env`. `database`/`table` задают рецепт
  сделок. В примере — схема из quant_main `moex_stock.t_trade`, HTTP 8123.
  Для HTTPS указать `secure: true`, нужный порт и при необходимости `ca_cert`,
  `client_cert`, `client_cert_key`. Проверка TLS не отключается.
- Уточнить `price_unit`, `size_unit` и timezone по документации и контрольной выборке источника.
  `price_multiplier: 1.0` для прямого ClickHouse повторяет исходный HTTP loader;
  gRPC int64 price делится на 1 000 000 по контракту SDK. Размер лота и перевод
  количества в акции/контракты **не предполагаются**. Заготовки unit-полей
  явно обозначают, что единицы ещё нужно подтвердить до использования в модели.

Локальный профиль исключён из Git. Не копировать `.env.conf`, ключи и endpoints
в tracked config. Если среда запуска уже задаёт секреты, запускайте harness
через него; harness сам не исполняет shell/.env из quant_main.
В manifest источник протокола обозначается как `bundled` или `quant_main`.
Хеш относится к файлу встроенной схемы или к дереву generated-файлов внешнего SDK.

## Локальные данные и получение минутных свечей

Начните с [проверки локальных данных и выбора источника свечей](../../docs/data-catalog/local-first.md).

Сначала проверить запрос без соединения. `--dry-run` не проверяет права/сертификаты
и не оценивает количество строк, а показывает точные параметры и бюджеты:

```bash
.venv/bin/python scripts/af.py data fetch --source grpc \
  --symbols CHMF NLMK --board TQBR \
  --start '2024-06-03T10:00:00+03:00' --end '2024-06-03T10:30:00+03:00' \
  --output data/samples/pair-grpc --dry-run
```

После настройки профиля выполнить ту же команду без `--dry-run`.
`--kind bars-1m` используется по умолчанию и сохраняет OHLCV в `bars.parquet`. Для двух файлов со сделками и свечами укажите `--with-trades`. Для одних сделок — `--kind trades`.

Альтернативный путь с теми же границами:

```bash
.venv/bin/python scripts/af.py data fetch --source clickhouse \
  --symbols CHMF NLMK --board TQBR \
  --start '2024-06-03T10:00:00+03:00' --end '2024-06-03T10:30:00+03:00' \
  --output data/samples/pair-clickhouse
.venv/bin/python scripts/af.py data inspect data/samples/pair-clickhouse
```

Выбор даты/инструментов должен соответствовать доступному каталогу.
Уменьшить период, если превышен лимит. Повторный запуск требует нового каталога;
без `--output` он создаётся автоматически. Не удалять предыдущий результат для retry.

Начальные ограничения: 1 день, 20 инструментов, 100 000 исходных строк суммарно,
64 MiB для накопленных DataFrame и опубликованных Parquet, чанки по 30 минут,
30 секунд на запрос, 120 секунд на всю команду. Для ClickHouse также задаются
10 млн прочитанных строк, 1 GiB чтения, 512 MiB памяти на запрос. Переопределение
явно: `--max-days`, `--max-rows`, `--max-bytes`, `--chunk-minutes`,
`--timeout-seconds`, `--job-timeout-seconds`, `--max-rows-to-read`,
`--max-bytes-to-read`, `--max-memory-bytes`.

Предел DataFrame проверяется после получения блока/ответа и не является жёстким
пределом RSS процесса; gRPC дополнительно ограничивает размер сообщения и число
сообщений во время чтения. Серверные CH-лимиты применяются **к каждому запросу**,
не ко всей серии. Общие клиентские row/byte/time бюджеты относятся ко всей загрузке.

## Произвольный SQL к ClickHouse

Параметры передаются отдельно, не через подстановку строк. Результат сохраняется
как есть: единицы, timezone и смысл полей зависят от SQL, автоматической обработки
как сделок нет. SQL и параметры остаются в локальном `request.json`.

```bash
.venv/bin/python scripts/af.py data sql \
  --query templates/data-query/trades.sql \
  --parameters templates/data-query/parameters.example.json \
  --output data/samples/custom-query
.venv/bin/python scripts/af.py data inspect data/samples/custom-query
```

Для собственных запросов хранить SQL/parameters в `workspaces/` и указывать их пути.
Нужна учётная запись с реальными read-only правами и доступом к разрешённым таблицам.
По умолчанию клиент передаёт `readonly=1`. Для учётной записи ClickHouse
с серверным режимом 2 в секции clickhouse укажите `"readonly": 2`. В обоих режимах клиент задаёт лимиты и `*_overflow_mode=throw`; несовместимые настройки
вызывают ошибку. Это не SQL sandbox: внешние table functions, UDF и доступ к другим
источникам ограничиваются на сервере. Нельзя заменять это проверкой префикса SELECT.
Не ослаблять лимиты через SQL SETTINGS. `LIMIT` в самом SQL — явная часть выборки,
а не доказательство полного покрытия. Клиент использует `query_limit=0` и не
добавляет неявный LIMIT. Основание: [ClickHouse Connect](https://github.com/ClickHouse/clickhouse-connect),
[query limits](https://clickhouse.com/docs/operations/settings/query-complexity).

## Контракт результата

- `request.json` — запрос, профиль по имени и budgets; без credentials.
- `manifest.json` — `running/complete/failed`, версии Python-пакетов, hashes
  адаптеров, generated SDK для gRPC, таблица/множитель цены, hashes/схемы файлов.
- `quality.json` — строки, временные границы, дубли, unknown aggressor, пустые
  чанки и units; для SQL — строки/null counts. `coverage_verified` всегда false:
  успешный ответ сервера сам по себе не доказывает полноту.
- Файлы Parquet публикуются после успешного чтения всех чанков. Читатель требует
  `status=complete`; `data inspect` сверяет hashes данных и метаданных.

Сделки: `time` в UTC, `symbol`, `board`, uint64 `trade_id`, `price`, `size`,
`aggressor_side` BUY/SELL/UNKNOWN. Границы `[start,end)`; naive source timestamps
локализуются по профилю. Цена ниже 50 допустима. Нулевые/нечисловые цены и размеры
дают ошибку. Идентичные дубли убираются и считаются; конфликтующие — ошибка.
Область trade ID: инструмент + board + календарная дата в timezone источника;
это допущение требует подтверждения для иной секции/ночной сессии.

У свечей UTC `bar_start`, `bar_end`, OHLC и объём. В режиме `--with-trades` добавляются `trade_count` и VWAP.
Равные timestamps упорядочены по числовому trade ID. Пустые минуты не заполняются.
Запрос свечей должен начинаться и заканчиваться на границе минуты.
`bar_end` — математическая граница, не подтверждённое время доставки данных.

При ошибке — ненулевой exit code, failed manifest и отсутствие опубликованного
Parquet. Raw server errors не сохраняются, чтобы не раскрывать connection details;
gRPC сообщает status code. Timeout/прерывание останавливает клиент, но не доказывает
отмену вычисления на сервере. Автоматического retry/resume здесь нет.

## Граница со стратегиями и дальнейшие этапы

Свежий sample ещё не является входом любой из трёх стратегий. Для дневного Paris
Alpha уже есть узкий [import-prices](../../docs/local-research.md): нормализованные
сделки за полный день + подготовленные dividends/macros/split metadata → incoming
набор → новая версия через update. Правило цены last-trade явное; arbitrary SQL
и официальный close не подставляются автоматически. Минутному evaluator нужны
свой контракт свечей и context, его адаптация отдельна. Не подменять downloader
согласованные данные/правила baseline.

Дальше: повторный smoke поставляемой версии на рабочем месте и сверка дневного импорта, расширение модельных адаптеров, затем
серверный provider (job/dataset/export) и SQL engine над Parquet. Контракт локального
артефакта уже отделён от транспорта; общий серверный API не навязывается этой реализацией.
[Архитектура данных](../../docs/design-docs/data-access.md),
[план реализации](../../docs/exec-plans/active/0005-local-data-connectors.md).
