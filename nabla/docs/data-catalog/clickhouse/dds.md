# ClickHouse database `dds`

Status: all seven schemas are **reported** from internal documentation; none
has been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-08; the source page was last
edited 2026-03-16. No database query, website request or payload inspection was
performed. Document-author identities, source URLs, locations and row values
were intentionally omitted. Physical DDL, upstream sources, collection rules,
cluster placement, access, ownership, engines, keys, coverage, freshness,
retention and approved consumers remain unresolved.

The tables describe scraped prices and commercial offers. This catalog records
schema metadata only and does not authorize visiting source URLs, bulk sampling,
location profiling, JSON payload extraction, export or trading use.

## Object index

| Table | Reported purpose |
|---|---|
| `t_report_spider_data_bars` | bullion/bar prices |
| `t_report_spider_data_ccy` | currency prices/rates |
| `t_report_spider_data_metals` | metal prices |
| `t_report_spider_data_crypto_exchanges` | rates from cryptocurrency exchangers and exchanges |
| `t_report_spider_data_transfers` | prices/rates from payment-system websites |
| `t_report_spider_src` | source registry |
| `t_universal` | discriminator-tagged JSON messages |

## Shared price-report shape

The bullion, currency and metal tables share the following fields:

```text
ulid FixedString(26) [+]
src_id Int32 [+]
name String [+]
time DateTime64 [+]                   -- price/value timestamp
load_timestamp DateTime64 [+]
bid Decimal64(6) [-]
offer Decimal64(6) [-]
pipeline_timestamp DateTime64 [+]     -- parser-run timestamp
city String [-]
latitude Decimal64(6) [-]
longitude Decimal64(6) [-]
branch_name String [-]
volume String [-]
base_ccy String [-]
sending_time DateTime64 [+]
write_time DateTime64 [+]
```

`t_report_spider_data_bars` additionally reports `weight Decimal64(6) [+]` and
does not report `rate_type`. Both `name` and `base_ccy` are described as the
kind of bar. `t_report_spider_data_ccy` and
`t_report_spider_data_metals` instead report `rate_type String [+]`; their
`name`/`base_ccy` descriptions both identify the currency or metal kind.

The source does not define the difference between `name` and `base_ccy`, the
meaning or unit of string-valued `volume`, bid/offer perspective, price quote
currency, weight units, rate-type domain or location accuracy. Source `+`/`-`
markers are reported requiredness, not verified nullability.

## `t_report_spider_data_crypto_exchanges`

```text
ulid FixedString(26) [+]
src_id Int32 [-]
time DateTime64 [+]                   -- message-send time
ticker_to_sell String [-]
ticket_to_sell_additional_info String [-]
ticket_to_buy String [-]
ticket_to_buy_additional_info String [-]
exchange_url String [-]
exchange_description String [-]
exchange_volume String [-]
exchange_reserve Decimal64(6) [-]
exchange_type String [-]
selling_base_price Decimal64(6) [-]
buying_base_price Decimal64(6) [-]
min_amount Decimal64(6) [-]
max_amount Decimal64(6) [-]
load_timestamp DateTime64 [-]
pipeline_timestamp DateTime64 [-]
write_time DateTime64 [+]
```

The `ticket_*_additional_info` spelling is retained exactly as reported even
though the related fields use `ticker_*`. Asset namespaces, chain/network,
fiat/crypto units, direction conventions, fees, reserve/volume units, venue
identity, quote validity and scraper receipt/publication time are absent.

## `t_report_spider_data_transfers`

```text
ulid FixedString(26) [+]
src_id Int32 [-]
time DateTime64 [+]                   -- message-send time
reference_sum Int32 [-]
country_code String [-]
country_name String [-]
ccy_id Int32 [-]
ccy_code String [-]
ccy_name String [-]
ccy_rate Decimal64(6) [-]
amount_from Decimal64(6) [-]
amount_to Decimal64(6) [-]
min_receiving_amount Decimal64(6) [-]
max_receiving_amount Decimal64(6) [-]
sending_commission Decimal64(6) [-]
sending_transfer_commission Decimal64(6) [-]
sending_amount_discount Decimal64(6) [-]
sending_commission_discount Decimal64(6) [-]
exchange_rate_type String [-]
exchange_rate_discount Decimal64(6) [-]
payment_method String [-]
receiving_method String [-]
description String [-]
load_timestamp DateTime64 [-]
pipeline_timestamp DateTime64 [-]
write_time DateTime64 [+]
```

`ccy_id` is described as a country identifier despite its currency-oriented
name. The two `*_receiving_amount` fields are described as minimum/maximum
amounts “for sending.” Currency side, commission/discount units, inclusive
amount bands, corridor direction and identifier standards are not documented.

## `t_report_spider_src`

```text
ulid FixedString(26) [+]
time DateTime64 [+]                   -- message-send time
src_id Int32 [+]
src_name String [+]
src_url String [+]
write_time DateTime64 [+]
```

The table appears to map `src_id` to source metadata, but uniqueness,
versioning, effective intervals, deletion behavior and URL sensitivity are
unresolved. Source URL values must not be copied into this repository.

## `t_universal`

```text
ulid FixedString(26) [+]
time DateTime64 [+]                   -- message-send time
discriminator String [+]              -- reported values: 7, 8, 9, 10, 11
payload String [+]                    -- JSON text
write_time DateTime64 [+]
```

The mapping from discriminator values to payload schemas is not documented.
`payload` remains an opaque, potentially sensitive envelope: no row-level
inspection or downstream use is approved by this inventory. JSON validity,
schema evolution, message provenance, deduplication and error handling are
unknown.

## Contract cautions

- `time` changes meaning: price timestamp in the first three tables and
  message-send time in the remaining four.
- `load_timestamp`, `pipeline_timestamp`, `sending_time` and `write_time` lack
  precision/timezone and causal-order guarantees; publication/effective time
  is not consistently represented.
- `src_id` requiredness differs between table families, and no referential or
  temporal integrity with `t_report_spider_src` is established.
- Location fields may identify individual branches and require owner/privacy
  review before any value-level use.
- Scraped website content may change retroactively; no source checksum,
  scrape-run ID, revision marker or deletion/tombstone is documented.
- Exact business grain and stable keys are absent from every table; `ulid`
  generation and rerun stability are unknown.

## Verification priorities

1. Metadata-only DDL for exact names/types, nullability, engines, keys,
   partitions, TTL and distributed/local topology.
2. Identify approved upstream sources and collection/legal lineage without
   persisting URL values; define source-registry versioning and `src_id` joins.
3. Establish business grain, scraper rerun/revision behavior, timestamp clock
   domains and point-in-time-safe selection.
4. Resolve duplicated/colliding field semantics, reported typos and units for
   price, weight, volume, reserve, transfer amounts, fees and discounts.
5. Obtain discriminator-to-payload schemas and classification approval before
   any bounded JSON inspection.
6. Record coverage, freshness, retention, accountable owner and approved
   aggregate research or simulation use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
