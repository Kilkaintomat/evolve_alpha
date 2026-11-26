# MDH SDK для кванта

Начните с [команд загрузчика](../README.md). Для OBVWAP есть рецепты [пары акций](../pair-depth.md) и [валюты или одной серии фьючерса](../fx-futures-depth.md). Если у нужного RPC пуста колонка nabla_cli [реестра](rpc.csv), используйте Python-клиент соответствующего сервиса. Полный SDK входит в клон.

## Установка и выбор RPC

Из корня клона выполните команду для Python 3.12. Она ставит зависимости из lock и собирает пакет из локальных исходников. Для сборки нужен setuptools 82.0.1 из доступного зеркала или кэша.

```sh
.venv/bin/python -m pip install -r requirements-data.lock.txt ./integrations/market-data/sdk
rg 'GetOfficialClosingPrice,|GetTradeVolumeForDay,' integrations/market-data/sdk/rpc.csv
.venv/bin/python integrations/market-data/daily_requests.py --symbol SBER --date 2024-06-03
```

Пример создаёт два запроса в памяти. Для цены закрытия задаёт интервал между московскими полуночами, для объёма — метку начала выбранной даты. Поле symbol у запроса объёма имеет семантику LIKE, поэтому пример принимает тикер без подстановок. В контуре сверьте трактовку даты, границы выборки, масштаб цены, объём в деньгах или штуках и время публикации. Исходные поля ответа сохранены в [официальной цене](mdh_sdk_py/proto/mdh_mds.official_closing_price.proto) и [дневном объёме](mdh_sdk_py/proto/mdh_mds.trade_volume_for_day.proto).

| Сервис | RPC | Основное назначение |
|---|---:|---|
| MarketDataService | 78 | Рыночные данные, сделки, цены, объёмы и книги |
| MarketDataEFXService | 79 | Данные EFX |
| MarketDataLPService | 16 | Данные поставщиков ликвидности |
| MarketDataQuantaService | 50 | Наборы Quanta |

Для точного имени и типа ищите в [реестре 223 RPC](rpc.csv). Пустое поле nabla_cli означает доступ через Python SDK. Поле local_check различает сверку дескриптора, проверку сериализации запроса и вызов через локальный mTLS. Чтобы проверить доступ к методу и наличие данных, выполните небольшой запрос с настроенным профилем.

## Как вызвать из Python

В следующий фрагмент передаются настроенный mTLS-канал и сообщение `closing` из [примера](../daily_requests.py). Канал можно создать через `mdh_sdk_py.client.get_channel_secure` с локальными путями к CA, ключу клиента и сертификату, а также адресом из профиля. Явный таймаут и отмена потока ограничивают запрос.

```python
from mdh_sdk_py.generated.mdh_mds_api_pb2_grpc import MarketDataServiceStub

def first_close(channel, closing):
    stream = MarketDataServiceStub(channel).GetOfficialClosingPrice(closing, timeout=10)
    try:
        return next(iter(stream), None)
    finally:
        stream.cancel()
```

Высокоуровневый `from mdh_sdk_py.client import ClickHouseClient` сохранён для прежних сценариев. Несмотря на имя, этот класс принимает gRPC-канал. Его методы могут агрегировать чанки и удалять дубли. Штатный `af.py data fetch` принимает исходный поток GetTrades и применяет бюджеты NABLA. Произвольный вызов SDK требует своих лимитов.

Для прямого ClickHouse есть рецепты [сделок TQBR](../../../templates/data-query/trades.sql) и [лучшей котировки FX](../../../templates/data-query/fx-best-quote.sql) с [параметрами примера](../../../templates/data-query/fx-best-quote.parameters.json). Их запускает `af.py data sql --query … --parameters … --output …`. У FX-рецепта интервал в UTC и одинаковые отметки времени могут встречаться несколько раз. Перед рыночным использованием сверяют физическую схему, порядок событий и покрытие.

[Версия архива, границы переноса и проверки совместимости](../../../docs/references/quant-main-review.md)
