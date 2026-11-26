# Сделки и OBVWAP для двух акций

Вопрос кванта — как меняются котировки каждой ноги при увеличении запрошенной глубины? Возьмём CHMF и NLMK, одно окно в пять минут и две глубины. Рецепт восходит к try_dataset_stocks.py из quant_main. Для обоих инструментов используются прежние mTLS-настройки профиля STOCKS. Из корня клона:

```sh
.venv/bin/python scripts/af.py data fetch --source grpc --kind pair-depth \
  --symbols CHMF NLMK --board TQBR --depths 100 500 \
  --start 2024-06-03T10:00:00+03:00 --end 2024-06-03T10:05:00+03:00 \
  --output data/samples/pair-depth
.venv/bin/python scripts/af.py data inspect data/samples/pair-depth
```

Для проверки параметров без соединения добавьте к первой команде `--dry-run --profile-file config/data.example.json`. Обычному запуску нужен настроенный профиль. Бюджеты строк, байтов и времени относятся ко всей выборке.

В trades.parquet сохранены сделки GetTrades обеих бумаг, включая время, ID, цену и количество. Таблица obvwap.parquet содержит ответ GetOBVWAPVolume. Сравнивайте ask_value по глубинам для покупки, bid_value — для продажи, отдельно по каждой бумаге. Пример чтения после успешной загрузки:

```python
import pandas as pd

book = pd.read_parquet("data/samples/pair-depth/obvwap.parquet")
ask = book.pivot(index=["symbol", "bucket_start"], columns="max_depth_share", values="ask_value")
print(ask.reindex(columns=[100, 500]).head())
```

- depth передаётся как max_depth_share, цена книги сохраняется как исходный double. Базу глубины (акции или лоты), масштаб цены, поведение при нехватке ликвидности и совместимость с ценой сделок подтвердите по известному наблюдению на рабочем подключении. Рецепт не переводит глубину в рубли.
- bucket_interval=60, units=second. bucket_start — начало минутного интервала в UTC. Для решения внутри минуты результат за всю эту минуту содержит будущие события. Использование после закрытия минуты также требует сведений о задержке публикации.
- Пустая сторона остаётся пустой. Интервалы без ответа и пропуски одной ноги не заполняются. Для каждого пустого интервала в quality.json указаны бумага, глубина и границы чанка. Правая граница исключена. Эти котировки сами по себе не доказывают достижимую цену исполнения пары.

[Настройка соединения и лимитов](README.md) · [Схема стаканных расчётов](../../docs/data-catalog/clickhouse/moex_stock.md)
