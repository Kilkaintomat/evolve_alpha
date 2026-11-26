# ClickHouse database `sberpool`

Status: all three schemas are **reported** from internal documentation; none
has been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-05-26. No database query was run. Document-author identities and
row values were intentionally omitted. Physical DDL, cluster placement, access,
ownership, engines, keys, coverage, freshness, retention and approved consumers
remain unresolved.

Client and trader books may expose segmented internal liquidity and pricing.
This catalog records schema metadata only and does not authorize value sampling,
cross-book comparison, export, redistribution or trading use. Any value-level
check requires explicit Sberpool/data-owner and security approval with bounded
output review.

## Object index

| Table | Reported purpose |
|---|---|
| `t_order_book_flat` | common Sberpool order book |
| `t_client_order_book_flat` | client Sberpool order book |
| `t_me_order_book_flat` | trader Sberpool order book |

The source does not explain whether “common,” “client” and “trader” are
independent feeds, filtered projections, personalized views or stages of one
pricing pipeline. They must not be compared or combined until lineage and
entitlements are established.

## Shared reported schema

All three tables have the same documented shape:

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol LowCardinality(String) [+]
exchange_symbol LowCardinality(String) [+]
board_id String [-]
bid_price_1 Decimal(18,6)
bid_size_1 Decimal(18,6)
ask_price_1 Decimal(18,6)
ask_size_1 Decimal(18,6)
bid_price_2..50 Decimal(18,6)
bid_size_2..50 Decimal(18,6)
ask_price_2..50 Decimal(18,6)
ask_size_2..50 Decimal(18,6)
kafka_time DateTime64 [+]
write_time DateTime64 [+]
```

Source `+`/`-` markers are retained as reported requiredness and are not treated
as verified physical nullability. The supplied size types contain an extra
closing parenthesis (`Decimal(18,6))`); the likely `Decimal(18,6)` form above is
an explicit normalization inference that requires physical DDL verification.

## Reported semantics

- `time` is Market Connectivity collector processing time in MSK, not exchange
  or matching-engine event time.
- `kafka_time` is ClickHouse-Kafka connector processing time in MSK.
- `write_time` is ClickHouse write time.
- `symbol` is described as an index identifier including trading mode;
  `exchange_symbol` as the index code; `board_id` as `BoardType`/mode code.
- level 1 contains best bid (maximum buy price) and best ask (minimum sell
  price), with corresponding sizes.
- subsequent bid prices descend and ask prices ascend.

## Contract cautions

- Field names declare levels 2..50, while every subsequent-level description
  says `[2..10]`. Actual depth is unresolved despite the 50-level title.
- The word “index” in `symbol`/`exchange_symbol` descriptions may be literal or
  a copied description; instrument class and canonical symbology are unknown.
- Price and size share the same decimal type/scale, but units, lot size,
  currency and sentinel/default handling are absent.
- No state/reset, event sequence, source timestamp, snapshot ID or book version
  is documented. Correct current-book and replay reconstruction is therefore
  unsupported.
- Grain and uniqueness are unresolved. `(symbol, board_id, time)` is only a
  candidate and collector timestamps may collide or represent duplicate writes.
- No indication is given whether empty levels are zero, null, NaN or stale from
  a prior snapshot.
- Kafka topic/partition/offset are absent, so connector time alone cannot prove
  ingestion ordering.
- MSK is documented for collector and Kafka processing, but physical timezone
  parameters and precision are not shown.

## Verification priorities

1. Metadata-only DDL for exact level count, decimal types, nullability, engine,
   keys, partitioning, TTL and distributed/local topology.
2. Establish lineage and entitlement differences among common, client and
   trader books before any value comparison.
3. Define snapshot grain, reset/empty-level behavior, version/correction rules
   and point-in-time/current-book reconstruction.
4. Identify source event time and sequence; record clock domains and causal
   ordering for collector, Kafka connector and ClickHouse write times.
5. Qualify instrument/board symbology, price currency/tick and size/lot units.
6. Record coverage, cadence, retention, owner and approved aggregate-only
   downstream research or simulation use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
