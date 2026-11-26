# Проверка локальных data connectors

Дата: 2026-11-13. Объект: `src/alpha_factory/data/`, команды `af.py data`.

Актуальный расширенный прогон перед поставкой: [bank demo review](bank-demo-review.md).
Ниже сохранена исходная проверка интеграции.

## Основание интеграции

- Архив quant_main SHA256:
  `fa74158821552ef8480abd763617cbf278099ef6daa565b3124adbc804ba579d`.
- MDH generated contract: `MarketDataService.GetTrades`, unary → stream;
  request содержит database, symbol, trading session, timestamp interval.
- Из исходного SDK взяты контракт и масштаб цены 1e-6. Generated-код загружается
  из явно заданного локального `sdk_root`, его hash входит в каждый manifest.
  Верхние wrappers SDK не вызываются: они заранее дедуплицировали trade IDs,
  собирали поток без общего лимита и не задавали deadline.
- ClickHouse HTTP: схема `moex_stock.t_trade` и поля сверены с исходным loader.
  Прямой driver использует typed parameters и не импортирует legacy-модуль с
  посторонними write-операциями. API сверены с [документацией драйвера](https://github.com/ClickHouse/clickhouse-connect)
  и установленной версией 0.8.17.

## Наблюдённые проверки

Пройдено 30 тестов: 9 data behavior + 4 gRPC integration + 5 harness +
12 исходных candle evaluator. Проверка структуры репозитория и skill validator
пройдены. Проверка подключения к источникам ещё предстоит.

`tests/test_data_access.py`: разбиение по чанкам даёт одинаковые свечи;
цены <50 сохраняются; правая граница исключается; naive source time становится UTC;
unknown aggressor не теряется; идентичные дубли считаются, конфликтующие отклоняются;
пустой ответ имеет схему; некорректные значения и общий бюджет дают ошибку;
источник закрывается; ClickHouse получает отдельные параметры, read-only/throw
и query_limit=0; provider errors не раскрывают текст с секретами;
dry-run не соединяется с сетью; существующая папка не перезаписывается;
изменение готового Parquet обнаруживается по hash.

`tests/test_quant_grpc.py`: настоящий generated SDK из архива, локальный gRPC server,
временные тестовые сертификаты и mutual TLS, полный вызов CLI в дочернем процессе.
Проверены цена/числовой порядок trade IDs/свеча, stream budget, RPC deadline и общий
timeout. Сервер выдаёт **искусственные fixtures**, не рыночные данные. В тестах используются только тестовые адреса и учётные данные.

Повторить обычные проверки, включая локальный mTLS со встроенной схемой (нужны data lock, OpenSSL и доступ к loopback):

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:backtests/pairs-minute/reference \
  .venv/bin/python -m unittest discover -s tests -p 'test_*.py'
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=backtests/pairs-minute/reference \
  .venv/bin/python -m unittest discover -s tests/reference -p 'test_*.py'
python3 scripts/check_repo.py
```

Для дополнительной сверки с оригинальным серверным dispatcher и клиентом SDK укажите его локальную копию:

```bash
QUANT_MAIN_ROOT=/path/to/quant_main PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -m unittest discover -s tests -p test_quant_grpc.py
```

## Осталось подтвердить на рабочем подключении

1. Короткая выборка через каждый настроенный профиль, включая пустой интервал.
   Сверить несколько исходных trades и минут OHLCV/VWAP, units/lot size,
   торговую секцию, масштаб цены, timezone и область уникальности ID.
2. Выгрузки gRPC/ClickHouse не считать одинаковыми, пока не проверено, что они
   читают одно покрытие/версию источника. Вход mutable; snapshot пока не доступен.
3. ClickHouse: реальный read-only account, ограничения разрешённых источников,
   запрет записи/внешних функций в тестовом контуре, отказ вместо усечённого
   ответа при превышении лимитов. Здесь driver проверялся с подставным клиентом,
   живого ClickHouse не было. Превышение серверных лимитов может проверяться
   гранулярно; локальный byte budget не является точным пределом памяти процесса.
4. Проверить workflow в GigaCode CLI. До проверки autodiscovery явно попросить
   агента прочитать `.agents/skills/data-download/SKILL.md`.

Для приёмки интеграции нужны результаты этих проверок. Серверный Alpha Factory job API и SQL по S3 — следующий этап.
