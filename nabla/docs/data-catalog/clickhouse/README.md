# Справочник ClickHouse

Выберите базу. Внутри карточки ищите имя таблицы или поля по заголовкам. Например, для полей стакана начните с moex_stock, для дивидендов — с kfi. Из корня клона можно сразу найти нужный раздел:

```sh
rg -n -i "^(#.*t_corporation_event|#.*t_order_book_flat)" docs/data-catalog/clickhouse
```

Карточки сохраняют английские имена, типы, условия доступа и ограничения из документации источника. Предложения по проверке в карточках принадлежат источнику. Для запроса нужны конкретная задача, доступ и бюджет. Большинство определений имеют статус reported. В карточках отдельно отмечены выборочные проверки. Наличие поля в источнике не устанавливает его физический тип, доступность или полноту истории на вашем профиле.

## Биржевые акции, производные, FX и внебиржевой рынок

| База | Содержание | Статус в источнике |
|---|---|---|
| [moex_stock](moex_stock.md) | equity market events, books and views | reported with selected bounded observations |
| [moex_derivative](moex_derivative.md) | derivatives market events, books and views | reported with selected bounded observations |
| [moex_fx](moex_fx.md) | FX market events, books and views | reported |
| [moex_otc](moex_otc.md) | OTC Monitor trades and instruments | reported |
| [moex_iss](moex_iss.md) | ISS-derived yields/options | reported; entitlement gate |
| [plaza](plaza.md) | Plaza II reference, risk and trades | reported |

## Справочники, ставки, облигации и товарный рынок

| База | Содержание | Статус в источнике |
|---|---|---|
| [kfi](kfi.md) | rates, events and instrument parameters | reported |
| [cbr](cbr.md) | scraper-fed CBR data | reported |
| [bonds_aggregator_mc](bonds_aggregator_mc.md) | internal bond orders/trades/analytics | schema-only |
| [nfa](nfa.md) | RUONIA OIS fixing | reported |
| [spimex](spimex.md) | SPIMEX quotes, trades, books and indices | reported |

## Котировки, исполнение и маршрутизация

| База | Содержание | Статус в источнике |
|---|---|---|
| [efx](efx.md) | consolidated EFX contracts | schema-only/restricted |
| [efx_views](efx_views.md) | deduplication and compatibility views | reported/unresolved |
| [efx_prices](efx_prices.md) | EFX books and anomaly output | reported/restricted |
| [efx_prices_plus_plus](efx_prices_plus_plus.md) | EFX++ prices and books | reported/restricted |
| [efx_execution_strategy](efx_execution_strategy.md) | ILP, RFQ, SOR/SOM, TCA and controls | schema-only/restricted |
| [mdh_fx](mdh_fx.md) | FX turnover, alerts and extractor views | schema-only/restricted |
| [sbertrade](sbertrade.md) | trades, definitions, books and benchmarks | reported |
| [sberpool](sberpool.md) | segmented 50-level books | reported |
| [ntpro](ntpro.md) | provider-specific books and metadata | reported |

## Остальные системы и аналитические наборы

| База | Содержание | Статус в источнике |
|---|---|---|
| [algoplatform](algoplatform.md) | executions and order frequency | schema-only |
| [dds](dds.md) | scraped market/reference feeds | schema-only |
| [fads](fads.md) | 50-level client order books | schema-only/restricted |
| [fitp_pricer](fitp_pricer.md) | OFZ curves and model prices | reported |
| [india](india.md) | quotes, indices, CBonds closes | reported |
| [lims](lims.md) | positions | schema-only/restricted |
| [murex](murex.md) | curves and volatility surfaces | reported |
| [papa](papa.md) | algorithm PnL and quote events | schema-only/restricted |
| [prime](prime.md) | news, macro calendar and quotes | schema-only/licensing gate |
| [quanta](quanta.md) | model signals/prices and profile parameters | schema-only/restricted |
| [spfi](spfi.md) | standardized derivatives/FpML | reported |
| [spider](spider.md) | bond quotes and crypto rates | schema-only |
| [uni](uni.md) | Bloomberg B-PIPE best price | reported; entitlement gate |

Для интерпретации семи рядов индексов см. [проверенную в источнике выборку](../datasets/market-context.md). Для запросов из NABLA см. [команды и ограничения](../../../integrations/market-data/README.md). [Редакции и правила переноса](../../references/knowledge-intake.md)
