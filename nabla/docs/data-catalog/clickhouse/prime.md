# ClickHouse database `prime`

Status: all four schemas are **reported** from internal documentation; none has
been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-08; the source page was last
edited 2025-10-13. No database, news-feed or source-website query was run.
Document-author identities, news content, source URLs, example values and table
rows were intentionally omitted. Physical DDL, feed contracts, cluster
placement, access, ownership, engines, keys, coverage, freshness, retention and
approved consumers remain unresolved.

News text is licensed/proprietary content unless an accountable owner confirms
otherwise. Macro source URLs and narrative fields may also carry redistribution
constraints. This catalog records schema metadata only and does not authorize
content sampling, export, model training, redistribution or trading use.

## Object index

| Table | Reported purpose |
|---|---|
| `t_news` | Prime “Business feed” news stream |
| `t_calendar` | global economic-event calendar |
| `t_quotes_contracts` | futures-contract reference data |
| `t_quotes_market` | market-instrument quotes and session statistics |

## `t_news`

```text
ulid FixedString(26) [+]
time DateTime64(6) [+]                -- news publication time, MSK
guid String [+]
title String [+]
author String [+]
meta_keyword String [-]
html_text String [+]
links_tickers String [-]
categories_domain String [+]
categories String [+]
capture_time DateTime64(6) [+]        -- receipt time, MSK
kafka_time DateTime64(6) [+]
write_time DateTime64(6) [+]
```

The page describes `guid` as the unique news identifier. It does not define
GUID stability across updates/retractions, correction/version markers, language,
encoding, HTML sanitization, ticker/category serialization or story-thread
linkage. Title, author/source, keywords and HTML text remain outside value-level
inventory.

## `t_calendar`

```text
ulid FixedString(26) [+]
time DateTime64(6) [+]                -- event publication time, MSK
event_id UInt64 [+]
event_name String [+]
importance Enum [+]                   -- reported: 1 low, 2 medium, 3 high
actual Decimal64(4) [-]
previous Decimal64(4) [-]
forecast Decimal64(4) [-]
reference String [-]
reference_date DateTime64(6) [-]      -- reported-period end, MSK
revised Decimal64(4) [-]
unit String [-]
unit_check String [-]
category String [+]
category_group String [-]
country String [+]
country_code String [-]
country_groups String [-]
original_category String [-]
original_country String [-]
original_event String [-]
source String [-]
source_url String [-]
ticker String [-]
currency String [-]
date_span Bool [-]
last_update DateTime64(6) [-]
capture_time DateTime64(6) [+]
kafka_time DateTime64(6) [+]
write_time DateTime64(6) [+]
```

`previous` is described as the previous-period value including possible
revisions; `revised` is populated when that previous value is revised. The
contract does not preserve an explicit revision sequence or prior vintages.
`date_span=false` reportedly means exact event time is known; `true` means only
the date is known. How an unknown time is encoded in `time` is not documented.
The physical `Enum` labels/type and all controlled vocabularies remain unknown.

## `t_quotes_contracts`

```text
ulid FixedString(26) [+]
time DateTime64(6) [+]                -- receipt time, MSK
symbol String [+]
contract_months String [+]
contract_name String [+]
contract_size String [-]
currency String [-]
expiration_date Date32 [+]
first_delivery_date Date32 [-]
kafka_time DateTime64(6) [+]
write_time DateTime64(6) [+]
```

`contract_months` is described as a sequence of uppercase Latin letters
encoding contract months. `contract_size` is string-valued. Month-code grammar,
underlying, exchange, multiplier/unit, delivery/settlement type, tick, lifecycle
status, effective interval and record revision behavior are absent.

## `t_quotes_market`

```text
ulid FixedString(26) [+]
time DateTime64(6) [+]                -- publication time, MSK
symbol String [+]
flow_type Enum [+]                    -- reported: 0 Daily, 1 Stream
ask_price Decimal64(4) [-]
ask_size Int32 [-]
bid_price Decimal64(4) [-]
bid_size Int32 [-]
open_price Decimal64(4) [-]
close_price Decimal64(4) [+]
high_price Decimal64(4) [-]
low_price Decimal64(4) [-]
last_price Decimal64(4) [-]
last_size Int32 [-]
net_change Decimal64(4) [-]
price_percent_change Decimal64(4) [-]
last_52_week_high_price Decimal64(4) [-]
last_52_week_high_date Date32 [-]
last_52_week_low_price Decimal64(4) [-]
last_52_week_low_date Date32 [-]
open_interest Decimal64(4) [+]
previous_volume Int32 [+]
settle_price Decimal64(4) [+]
settlement_date Date32 [+]
trades_today Int32 [-]
volume Decimal18(2) [+]               -- exact reported notation
vwap_price Decimal32(4) [-]
yield Decimal32(4) [-]
capture_time DateTime64(6) [+]
kafka_time DateTime64(6) [+]
write_time DateTime64(6) [+]
```

The page says Daily and Stream use different instrument lists. It also notes
that `previous_volume` means the session before last for Pit Futures. The type
`Decimal18(2)` is retained exactly as supplied but does not match the surrounding
ClickHouse decimal notation; physical DDL must resolve it. `yield` is described
as yield at best bid rather than at the last or closing price.

## Contract cautions

- Source `+`/`-` markers are reported requiredness, not verified nullability.
- Publication, receipt, Kafka and ClickHouse timestamps are distinct; no
  ordering, clock-quality, late-arrival or correction guarantees are given.
- `t_calendar` cannot yet support vintage-correct macro surprise research:
  forecast snapshot time, original actual, complete revision history and release
  status are not established.
- Required quote/session fields may use defaults when inapplicable to a symbol
  or flow; zero-versus-missing semantics are unknown.
- Symbol namespaces, exchange/venue, asset class, quote currency, size/volume
  units, session calendar and corporate-action adjustment are undocumented.
- Daily and Stream rows may have different cadence and semantics; they must not
  be combined without a flow-specific contract.
- News ticker/category fields are strings with no array/delimiter contract.

## Verification priorities

1. Metadata-only DDL for exact decimal and enum types, nullability, engines,
   keys, partitions, TTL and distributed/local topology.
2. Obtain feed/license and approved-use constraints for news text, derived NLP
   features, macro data and quote redistribution before value access.
3. Establish news revision/retraction and macro release/vintage rules, including
   unknown event times and forecast observation time.
4. Define Daily/Stream grain, instrument universes, session/as-of semantics,
   late updates and point-in-time quote selection.
5. Resolve contract reference-data grammar and price, size, volume, yield,
   currency and adjustment conventions.
6. Record coverage, freshness, retention and accountable owner before dataset
   promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
