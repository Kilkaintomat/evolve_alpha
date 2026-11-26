# ClickHouse database `ntpro`

Status: all schemas and provider descriptions on this page are **reported**
from internal documentation; none has been observed from ClickHouse.

## Evidence boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-02-11. No database query was run. Author identity is intentionally
omitted. Cluster placement, physical DDL, access, current population and
freshness are unresolved.

The source expands NTPro as “NT Progress” and describes it as a MOEX Group
trading venue supporting FX, derivatives, metals and cryptocurrencies. This is
a dated reported description, not independently verified current ownership or
market coverage.

`[+]` reproduces the source marker; missing markers are not interpreted as
physical nullability. `DateTime64` precision/timezone must be verified except
where a field description explicitly says UTC.

## Reported liquidity-provider/feed codes

| `lp_name` | Source class | Reported role |
|---|---|---|
| `AKBA` | Band | AK Bars Bank quotes |
| `AKBARS_NKCBN1` | Band | AK Bars connection over FIX |
| `ALFA` | Band | Alfa Bank quotes |
| `CBOM` | Band | Credit Bank of Moscow quotes |
| `ECN` | Order | internal Alfa venue/order-book liquidity |
| `MEIN` | Band | MetallInvest/provider quotes |
| `RATES` | Band | NTPro internal aggregate/reference market feed |
| `SBER` | Band | Sber sources through FX Aggregator |
| `VTBX`, `VTBX3` | Band | VTBX quote connections |
| `RATES_KZ` | Band | reference quotes from Kazakhstan's KASE |
| `RATES_KZ_ORDER` | Order | reference order books from KASE |
| `PG_BepsOrderbook` | Order | Belarusian exchange order books via Sber Belarus |

The source reports `PG_BepsOrderbook` pairs EUR/BYN, RUB/BYN, CNY/BYN and
USD/BYN. Provider availability, entitlement, symbology and current universe
are not established by the dated page.

`RATES` is described as the default reference state for position conversion to
a base currency (normally USD) and portal analytics. That does not make it an
approved benchmark or authorize implicit aggregation with bank-specific books.

## Object index

| Object | Reported purpose |
|---|---|
| `t_security_definition` | provider-specific instrument definitions |
| `t_trading_session_status` | provider/feed trading-session status |
| `t_order_book_wide` | provider-specific vertical order book |
| `t_order_book_flat` | provider-specific horizontal 20-level order book |

## `t_security_definition`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | NTPro transaction-recording timestamp |
| `symbol` | `LowCardinality(String)` | `+` | Instrument code |
| `lp_name` | `LowCardinality(String)` | `+` | Liquidity-provider/feed name |
| `security_req_id` | `String` | `+` | Instrument request/code identifier |
| `no_related_sym` | `Int32` | `+` | Documented constant `1` |
| `active` | `String` | `+` | Instrument active flag, `Y` or `N` |
| `settl_date` | `Date32` | none | Value date / first SWAP leg date |
| `settl_date2` | `Date32` | none | Second SWAP leg value date |
| `min_qty` | `Decimal64(2)` | none | Minimum order quantity, Band only |
| `order_qty` | `Decimal64(2)` | `+` | Maximum quantity |
| `min_price_increment` | `Decimal64(6)` | `+` | Minimum price increment |
| `instrument_start_work` | `DateTime64` | none | Instrument work start, explicitly UTC |
| `instrument_end_work` | `DateTime64` | none | Instrument work end, explicitly UTC |
| `order_qty_step` | `Decimal64(6)` | `+` | Reported as quantity/number of steps |
| `has_counter_mode` | `FixedString(1)` | `+` | Counter-currency mode supported, `Y` or `N` |
| `min_order_counter_qty` | `Decimal64(6)` | none | Minimum counter-currency quantity |
| `order_counter_qty_step` | `Decimal64(6)` | none | Counter-currency quantity step |
| `capture_time` | `DateTime64` | `+` | Collector capture time |
| `reader_write_db_time` | `DateTime64` | `+` | Time data was sent for persistence |
| `write_time` | `DateTime64` | `+` | ClickHouse write time |

`lp_name` is part of the inferred instrument identity; `symbol` alone is not a
safe natural key. Exact natural key, reference-row versioning, Band versus
Order applicability, quantity currencies/units and work-window inclusivity are
unresolved.

The descriptions of `order_qty_step` and `order_counter_qty_step` use
step-count language despite the fields being quantities. Do not assume whether
they contain step size or number of steps until observed.

## `t_trading_session_status`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `lp_name` | `LowCardinality(String)` | `+` | Liquidity-provider/feed name |
| `time` | `DateTime64` | `+` | NTPro transaction-recording timestamp |
| `trading_session_id` | `String` | `+` | `Market Data` or `Trade Data` |
| `trad_ses_status` | `Int32` | `+` | Documented constant `2` |
| `text` | `String` | none | Version text |
| `capture_time` | `DateTime64` | `+` | Collector capture time |
| `reader_write_db_time` | `DateTime64` | `+` | Time data was sent for persistence |
| `write_time` | `DateTime64` | `+` | ClickHouse write time |

The source column spelling is `trad_ses_status`, not
`trading_session_status`. If status is always `2`, session liveness likely
depends on event timing and/or absence of updates, but that is only an
**inference**. Version-text content is payload and outside inventory scope.

## `t_order_book_wide`

| Column | Reported type | Marker | Reported meaning |
|---|---|---:|---|
| `ulid` | `FixedString(26)` | `+` | Entity identifier |
| `time` | `DateTime64` | `+` | NTPro transaction-recording timestamp |
| `symbol` | `LowCardinality(String)` | `+` | Instrument code |
| `lp_name` | `LowCardinality(String)` | `+` | Liquidity-provider/feed name |
| `level` | `Int32` | `+` | Book level |
| `bid_size` | `decimal64(2)` | none | Bid quantity |
| `bid_price` | `decimal64(6)` | none | Bid price |
| `ask_price` | `decimal64(6)` | none | Ask price |
| `ask_size` | `decimal64(2)` | none | Ask quantity |
| `capture_time` | `DateTime64` | `+` | Collector capture time |
| `reader_write_db_time` | `DateTime64` | `+` | Time data was sent for persistence |
| `write_time` | `DateTime64` | `+` | ClickHouse write time |

Lowercase source spelling `decimal64` is preserved; ClickHouse type spelling
and physical scale must be verified. Snapshot identity is at least
provider/symbol/time/level by **inference**, but uniqueness and whether levels
are dense, one-based or independently updated are unresolved.

## `t_order_book_flat`

Reported horizontal 20-level book:

```text
ulid FixedString(26) [+]; time DateTime64 [+]
symbol LowCardinality(String) [+]; lp_name LowCardinality(String) [+]
bid_size_{1..20} Decimal64(2); bid_price_{1..20} Decimal64(6)
ask_price_{1..20} Decimal64(6); ask_size_{1..20} Decimal64(2)
capture_time DateTime64 [+]; reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

The source uses an ellipsis for intermediate levels. It does not state
deduplication, retention, update trigger, empty-level encoding, crossed-book
handling or whether all provider classes produce 20 levels.

## Consumer boundary

Every order-book consumer must preserve at least `lp_name`, `symbol` and
source/event time. Any consolidated best price, mid, spread, depth or benchmark
across providers requires a documented aggregation policy covering:

- eligible provider/feed codes and entitlements;
- Band versus Order source semantics;
- base/counter currency and quantity normalization;
- stale-provider detection and session/work-window filtering;
- timestamp alignment and latency treatment;
- crossed/locked markets and missing depth.

## Verification priorities

1. Run bounded `DESCRIBE TABLE`/`SHOW CREATE TABLE` for types, nullability,
   keys, engine, partitioning and TTL.
2. Establish timestamp precision/timezone; only instrument work windows are
   currently documented as UTC.
3. Confirm natural keys, version/dedup behavior and wide/flat snapshot cadence.
4. Qualify quantity units and base/counter currency semantics per symbol and
   provider class.
5. Observe bounded `lp_name`/symbol/date coverage and current provider universe
   without sampling proprietary book rows broadly.
6. Define approved provider aggregation and stale-feed rules before research or
   simulation use.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
