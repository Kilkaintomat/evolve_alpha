# ClickHouse database `india`

Status: schema documentation intake in progress; all table definitions on this
page are **reported**, not yet observed from ClickHouse.

## Evidence and notation

Source: internal documentation supplied by the user on 2026-09-07, last edited
2026-08-20. No database command was run, and the deployment/cluster containing
the logical database `india` is unresolved.

The source places `+` or `-` beside each field. Their meaning was not supplied,
so the marker is reproduced as `source marker` and must not be interpreted as
nullability, requiredness or any ClickHouse property. Likewise, the source type
spelling `Datetime(6, 'Europe/Moscow')` is retained verbatim. Whether the
physical type is `DateTime64(6, 'Europe/Moscow')` must be checked with
`DESCRIBE TABLE`.

## `india.t_stock_quotes`

Purpose: quote data.

| Column | Reported type | Source marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier in ClickHouse |
| `time` | `Datetime(6, 'Europe/Moscow')` | `+` | Processing time in the Market Connectivity collector; MSK |
| `symbol` | `LowCardinality(String)` | `+` | Instrument symbol |
| `board_id` | `LowCardinality(String)` | `+` | Exchange name |
| `bid` | `Decimal64(6)` | `+` | Bid price |
| `bid_size` | `Int64` | `+` | Bid volume |
| `ask` | `Decimal64(6)` | `+` | Ask price |
| `ask_size` | `Int64` | `+` | Ask volume |
| `kafka_time` | `Datetime(6, 'Europe/Moscow')` | `+` | Processing time in the ClickHouse-Kafka connector; MSK |
| `write_time` | `Datetime(6, 'Europe/Moscow')` | `+` | Write time in ClickHouse |

Contract cautions:

- `time` is documented as collector processing time, not an exchange event
  timestamp; market-event ordering and latency reconstruction are unresolved.
- Despite the column name `board_id`, its description says “exchange name”.
  The actual value domain and MOEX board semantics require verification.
- Snapshot/update grain, crossed-market handling, zero values, natural key,
  correction policy and duplicate behavior are unresolved.

## `india.t_index`

Purpose: index data.

| Column | Reported type | Source marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier in ClickHouse |
| `time` | `Datetime(6, 'Europe/Moscow')` | `+` | Processing time in the Market Connectivity collector; MSK |
| `symbol` | `LowCardinality(String)` | `+` | Instrument code |
| `price` | `Decimal64(6)` | `+` | Index price |
| `kafka_time` | `Datetime(6, 'Europe/Moscow')` | `+` | Processing time in the ClickHouse-Kafka connector; MSK |
| `write_time` | `Datetime(6, 'Europe/Moscow')` | `+` | Write time in ClickHouse |

Contract cautions:

- `time` is a collector processing timestamp, so the exchange event timestamp
  and authoritative daily-close selection rule are unresolved.
- Index universe, currency/units, correction behavior, grain and keys are
  unresolved.
- This table must not be treated as equivalent to the separately observed
  `moex_derivative.t_index` or `moex_stock.t_index` contracts without a bounded
  reconciliation.

## `india.t_close_price`

Purpose: closing-price data from CBonds.

| Column | Reported type | Source marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier in ClickHouse |
| `time` | `Datetime(6, 'Europe/Moscow')` | `+` | Report formation time; MSK |
| `isin` | `LowCardinality(String)` | `+` | Instrument ISIN |
| `price` | `Decimal64(6)` | `+` | Closing price |
| `type` | `LowCardinality(String)` | `+` | Closing-price/value type; documented values below |
| `source` | `LowCardinality(String)` | `+` | Quote source / exchange venue |
| `unit` | `String` | `-` | Price unit |
| `currency_iso` | `String` | `-` | Alphabetic ISO currency code for the price |
| `publication_date` | `Datetime(6, 'Europe/Moscow')` | `+` | Publication time on the KFI side; MSK |
| `use_date` | `Datetime(6, 'Europe/Moscow')` | `+` | Date/time from which the current value applies; MSK |
| `sending_time` | `Datetime(6, 'Europe/Moscow')` | `+` | Message write time to the GMSB Sigma Kafka topic; MSK |
| `write_time` | `Datetime(6, 'Europe/Moscow')` | `+` | Write time in ClickHouse |

Reported `type` values:

- `High Price`;
- `LastTrade`;
- `Legal Close Price`;
- `Low Price`;
- `NUMTRADES`;
- `Total Volume Buy/Sell (currency)`;
- `Total Number Buy/Sell`;
- `WeightedPrice (AVERAGE)`.

Contract cautions:

- The reported `type` domain mixes prices, counts and volumes. It is therefore
  **inferred** that `price` acts as a generic numeric payload for some rows;
  units and valid dimensional interpretation must be verified by type.
- A research as-of policy is unresolved. `time`, `publication_date`,
  `use_date`, `sending_time` and `write_time` describe different lifecycle
  stages and must not be interchanged.
- Revision/correction behavior, uniqueness by ISIN/source/type/date, coverage,
  currency conventions and the meaning of the `-` markers are unresolved.

## Physical-contract verification queue

For all three tables:

- exact `DESCRIBE TABLE` types, defaults and nullability;
- `SHOW CREATE TABLE`, engine, partition/order/primary keys and TTL;
- distributed/local table topology and cluster placement;
- bounded date coverage, row/symbol/ISIN counts and update cadence;
- duplicate and revision rules using the available lifecycle timestamps;
- responsible owner and approved research/simulation consumers.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
