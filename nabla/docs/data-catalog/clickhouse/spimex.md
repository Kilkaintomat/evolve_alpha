# ClickHouse database `spimex`

Status: all schemas on this page are **reported** from internal documentation;
none has been observed from ClickHouse.

## Evidence boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-02-10. No database query was run. Author identity is intentionally
omitted. Cluster placement, physical DDL, access, population, ownership and
freshness remain unresolved.

`[+]` reproduces the source marker; missing markers are not interpreted as
physical nullability. Unparameterized `DateTime64` needs precision/timezone
verification except where the source explicitly says MSK.

## Object index

| Object | Reported purpose |
|---|---|
| `t_oil_close_price` | spot/oil closing prices and daily RUB volume |
| `t_idx_close_price` | index closing prices |
| `t_fut_close_price` | futures daily close/statistics |
| `t_calendar` | futures contract/calendar CSV data |
| `t_fut_trades` | intraday futures trades |
| `t_fut_quotes`, `t_spot_quotes` | futures and spot BBO quotes |
| `t_fut_order_book_flat`, `t_spot_order_book_flat` | futures/spot 10-level books |
| `t_index` | intraday index values |

## Closing-price tables

### `t_oil_close_price`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | Effective timestamp/date for the closing price; prose also mentions book state |
| `symbol` | `String` | `+` | Instrument code |
| `price` | `Decimal64(2)` | `+` | Closing price |
| `size` | `Decimal64(2)` | none | Daily trade volume in rubles |
| `upd_id` | `Int32` | `+` | Update code in `HW` |
| `fix_date` | `DateTime64` | `+` | Date for which the closing price applies |
| `capture_time` | `DateTime64` | `+` | Service capture time |
| `reader_write_db_time` | `DateTime64` | `+` | Time sent to database |
| `write_time` | `DateTime64` | `+` | ClickHouse write time |

The identity/meaning of `HW`, relationship between `time` and `fix_date`,
revision order by `upd_id`, and whether `size` is monetary turnover rather than
physical size require verification.

### `t_idx_close_price`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
price Decimal64(2) [+]; upd_id Int32 [+]; fix_date DateTime64 [+]
capture_time DateTime64 [+]; reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

Time/update cautions are the same as `t_oil_close_price`. Index universe,
units, close methodology and correction policy are unresolved.

### `t_fut_close_price`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
open_interests Decimal64(2); value_money_usd Decimal64(2)
value_money_rub Decimal64(2); value_lots_last Decimal64(2)
open_interests_money_usd Decimal64(2)
open_interests_money_rub Decimal64(2); price_min Decimal64(2)
price_max Decimal64(2); price_last Decimal64(2); value_lots Decimal64(2)
price_open Decimal64(2); settlement_price Decimal64(2) [+]
avg_price Decimal64(2); settlement_price_delta Decimal64(2); count Int32
upd_id Int32 [+]; capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]; write_time DateTime64 [+]
```

Direct source conflicts:

- `price_min` is described as maximum contract price;
- `price_max` is described as minimum contract price;
- `settlement_price_delta` is described as previous-trading-day settlement
  price, not a difference;
- `symbol` is described as “indices” despite the futures-table purpose.

Do not resolve these by name alone. `settlement_price` is in contract currency,
but this table carries no currency/unit field; joining to a qualified calendar
or instrument definition is required.

## `t_calendar`

The source reports ingestion from a CSV published on the SPIMEX derivatives
calendar page. File version, download date, checksum and ingestion lineage are
not supplied.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; fut_series_code String [+]
fut_series_name String [+]; contract_type_name String [+]
contract_type_code String [+]; fut_type String [+]; underlying_asset String [+]
delivery_basis String; quotation String [+]; price_unit_type String [+]
base_assey_unit String [+]; contract_volume_in_base_unit Int32 [+]
delivery_lot_in_base_unit Int32; min_price_change_currency Int32 [+]
min_price_change_estimation Int32 [+]; contract_currency_name Int32 [+]
contract_currency_code Int32 [+]; first_trading_day Date32 [+]
last_trading_day Date32 [+]; write_time DateTime64 [+]
```

`base_assey_unit` is preserved as reported. `contract_currency_name Int32` is
suspicious because it is described as a name; both currency fields and minimum
price-change units require DDL/source-file verification. Natural key, series
versioning, delivery schedule and expired-contract retention are unresolved.

## Intraday trades, quotes and index

For the following feeds, `time` is explicitly collector/Market Connectivity
processing time in MSK—not exchange event time. `kafka_time` is ClickHouse-Kafka
connector processing time in MSK; `write_time` is database write time.

### `t_fut_trades`

```text
ulid FixedString(26) [+]; time DateTime64 [+]
symbol LowCardinality(String) [+]; exchange_symbol LowCardinality(String) [+]
board_id LowCardinality(String) [+]; price Decimal(18,6); size UInt32
id UInt64; initiator FixedString(1); kafka_time DateTime64 [+]
write_time DateTime64 [+]
```

The source notes `Decimal64(6) = Decimal(18,6)`. It calls `id` a unique trade
identifier but does not state scope. `initiator` is buy/sell direction without
a value domain or aggressor/passive definition. `symbol`/`exchange_symbol`
descriptions use index language, likely shared documentation; exact symbology
and board relationship need observation.

### `t_fut_quotes`

```text
ulid FixedString(26) [+]; time DateTime64 [+]
symbol LowCardinality(String) [+]; exchange_symbol LowCardinality(String) [+]
board_id LowCardinality(String) [+]; bid Decimal(18,6)
bid_size Decimal(18,6); ask Decimal(18,6); ask_size Decimal(18,6)
kafka_time DateTime64 [+]; write_time DateTime64 [+]
```

### `t_spot_quotes`

```text
ulid FixedString(26) [+]; time DateTime64 [+]
symbol LowCardinality(String) [+]; board_id LowCardinality(String) [+]
bid Decimal(18,6); bid_size Decimal(18,6)
ask Decimal(18,6); ask_size Decimal(18,6)
kafka_time DateTime64 [+]; write_time DateTime64 [+]
```

For both quote tables, quote-event time, units, empty/zero handling,
deduplication, crossed-market behavior and update trigger are unresolved.

### `t_index`

```text
ulid FixedString(26) [+]; time DateTime64 [+]
symbol LowCardinality(String) [+]; price Decimal(18,6) [+]
kafka_time DateTime64 [+]; write_time DateTime64 [+]
```

Index methodology, universe, currency/unit, update cadence and correction
behavior are unresolved.

## Flattened order books

Both tables are reported as maximum 10-level horizontal books:

```text
ulid FixedString(26) [+]; time DateTime64 [+]
symbol LowCardinality(String) [+]
board_id LowCardinality(String) [+]
bid_price_{1..10} Decimal(18,6); bid_size_{1..10} Decimal(18,6)
ask_price_{1..10} Decimal(18,6); ask_size_{1..10} Decimal(18,6)
kafka_time DateTime64 [+]; write_time DateTime64 [+]
```

`t_fut_order_book_flat` additionally includes
`exchange_symbol LowCardinality(String) [+]`; `t_spot_order_book_flat` does
not.

The source contains extra closing parentheses in all size type declarations.
The signature above normalizes these only as an **inference**. Intermediate
columns, actual maximum depth, empty-level encoding, book completeness,
snapshot trigger, retention and units require observation.

## Point-in-time boundary

Close datasets expose effective/fix date and ingestion timestamps but no
documented publication time. Intraday feeds expose collector/Kafka/write time
but no exchange event time. Therefore:

- close availability cannot be backdated to `fix_date` without publication or
  first-seen evidence;
- intraday ordering by `time` represents collector processing, not necessarily
  market-event order;
- latency and causal book/trade reconstruction are not approved;
- daily/intraday joins need an explicit first-available/as-of policy.

## Verification priorities

1. Resolve `price_min`/`price_max`, `settlement_price_delta`, calendar types and
   malformed book size types with bounded DDL.
2. Establish close-price revisions/publication availability and the meaning of
   `upd_id`/`HW`.
3. Identify whether any source exchange-event timestamp exists outside the
   reported intraday schemas.
4. Qualify calendar source file lineage, checksum/version and instrument/unit/
   currency join to close and intraday tables.
5. Establish keys, duplicate/correction rules, timestamp precision, engines,
   partitions, TTL and bounded date/symbol/board coverage.
6. Confirm trade `id` scope, `initiator` domain and size/price units.
7. Reconcile scale-two daily fields with scale-six intraday prices before
   research or simulation use.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
