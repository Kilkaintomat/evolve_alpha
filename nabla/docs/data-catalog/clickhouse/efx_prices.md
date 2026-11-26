# ClickHouse database `efx_prices`

Status: all contracts on this page are **reported** from internal
documentation; none has been observed from ClickHouse.

## Evidence and boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-08-05. No database query was run. Document-author identities and
row/query examples were intentionally omitted. Physical DDL, cluster placement,
access, ownership, lineage, coverage, freshness, retention and approved
consumers remain unresolved.

The database contains EFX trader order books and the output of an anomaly
model. Market data and model output may be proprietary; this inventory records
schema metadata only and does not authorize row sampling, export,
redistribution or production/research use.

## Object index

| Reported object | Purpose | Reported shape |
|---|---|---|
| `t_order_book_flat` | EFX trader spot/forward-point prices | horizontal, 20 levels |
| `t_order_book_wide` | same feed | vertical, one row per level |
| `t_anomaly` | anomaly-model output | one model result/message |
| `mv_order_book_flat_with_tenor` | tenor-enriched trader book | horizontal, 50 levels |
| `mv_order_book_wide_with_tenor` | tenor-enriched trader book | vertical |
| `vw_order_book_flat_with_tenor` | parameterized tenor book | horizontal, 20 levels |
| `vw_last_order_book_flat_with_tenor` | last rows by interval | horizontal, 20 levels |
| `vw_order_book_wide_with_tenor` | parameterized tenor book | vertical |
| `vw_last_order_book_wide_with_tenor` | last rows by interval | vertical |

The `mv_*` names come from headings; the page does not establish their physical
object kind. This contract substantially overlaps
[`efx_prices_plus_plus`](efx_prices_plus_plus.md), but the databases are kept
separate until lineage, generation and version differences are observed.

## Trader order books

The base and tenor-enriched books share this reported identity and state:

```text
ulid FixedString; time DateTime64; symbol string
state Enum('RESET'=0,'SET'=1)
type Enum('SPOT'=0,'FORWARD'=1,'SWAP'=2)
value_date_near DateTime64; value_date_far DateTime64
global_tradable Bool; global_indicative Bool; tier string; rate_id String
```

`t_order_book_flat` repeats `bid_size_N Int64`, `bid_price_N Decimal`, bid
tradable/indicative flags and corresponding ask fields through level 20. It
also reports `capture_time`, `reader_write_db_time` and `write_time` as
`DateTime64`.

`t_order_book_wide` stores `bid_size`, `bid_price`, `ask_size`, `ask_price`,
`level UInt32` and per-side tradable/indicative flags, plus the same ingestion
timestamps. The documentation does not explicitly state whether one row is a
single level, quote revision or side-pair; this grain needs verification.

`mv_order_book_flat_with_tenor` adds `tenor LowCardinality(String)` and reports
Decimal sizes and prices through level 50. Its heading names `mv_*`, schema
label names `vw_order_book_flat_with_tenor`, and example names
`t_order_book_flat_with_tenor`. `mv_order_book_wide_with_tenor` similarly has a
`t_order_book_wide` schema label and `t_order_book_wide_with_tenor` example.
Canonical names and object kinds are unresolved.

### State, product and version cautions

- Reset is described by NaN prices and zero sizes; two formulas spell zero as
  letter `O` in `BID_SIZE`, an apparent source typo.
- Upstream `type` is reportedly absent and derived as `FORWARD` when `TENOR`
  contains `PTS`, otherwise `SPOT`; the same page declares `SWAP` but says
  swaps do not occur.
- `value_date_far` is described as populated for forward points on swaps,
  contradicting the “no swaps” statement.
- `tradable=true, indicative=true` means visible but non-tradable;
  `false,false` means neither. `false,true` is undocumented.
- Old spot tiers are `TRADER1`..`TRADER4`, newer tiers are
  `TRADER5`..`TRADER8`; forward tier behavior changes around unspecified
  release 23.5.
- Spot `rate_id` is described as a 19-digit timestamp with nanosecond fraction;
  forward-point IDs use `fp` plus sequence and are expected to change. Treat
  this field as a versioned opaque ID.

## `t_anomaly`

```text
ulid FixedString(26) [+]
time DateTime64 [+]; dttm DateTime64 [+]
symbol String [+]; tenor String
type Enum('SPOT'=0,'PTS'=1) [+]
ask_price Decimal64(6) [+]; bid_price Decimal64(6) [+]
return_mid Float32 [+]; spread Float32 [+]; predict Bool [+]
kafka_offset UInt32 [+]; model_time DateTime64 [+]
kafka_capture_time DateTime64 [+]; kafka_sending_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Reported meanings:

- `time` is collector server receipt/capture time;
- `dttm` is model receipt time;
- `model_time` is completion and Kafka-send time from the model;
- `kafka_capture_time` is consumer receipt from Kafka;
- `kafka_sending_time` is message send time to Kafka;
- `type=SPOT` covers prices offered in Sberbank Markets for spot, pre-spot and
  forward deals; `PTS` means forward/swap points;
- `predict` is the model target/output flag.

The source provides no model name/version, feature set, training window,
threshold, label definition, score/probability, correction rule or deployment
effective dates. `return_mid` and `spread` lack formulas/units; upstream mapping
spells `SPRED`. `kafka_offset` alone is not a stable global key without topic
and partition. These gaps prevent reproducible or point-in-time-safe anomaly
research.

## Parameterized views

The four `vw_*` objects accept `start_time`, `end_time`, `symbol`, `type`,
`tenor` and `tier`. Comma-separated filters without spaces and empty strings
for “all” are documented. The `type` interface is described as names and/or
`0/1`, but must be checked against the declared enum before use.

The two `vw_last_*` objects also accept `bucket_interval Int32` and `units
String`, with units `millisecond`, `second` or `minute`. The source says the
interval must be greater than zero, but also permits zero with empty units for
the entire time range. Bucket origin, timezone, interval inclusion and “last”
tie-breaking are not defined.

Flat parameterized views expose levels 1..20, although their level-20
descriptions incorrectly say level 50. Wide views expose a single level-shaped
row. All price and size types are generic `Decimal`; precision and scale are
unresolved.

## Verification priorities

1. Run metadata-only `system.tables`, `DESCRIBE TABLE` and `SHOW CREATE TABLE`
   to establish exact names, object kinds, engines, dependencies, types, keys
   and TTL.
2. Compare physical lineage and version differences between `efx_prices` and
   `efx_prices_plus_plus`; do not assume one is a replacement or alias.
3. Establish timezone/precision, event ordering, corrections, reset semantics,
   tier history, tenor derivation and `rate_id` format transitions.
4. For `t_anomaly`, identify the accountable model owner, model/version and
   threshold/label semantics before any value-level validation.
5. Define topic/partition/offset identity and causal ordering across collector,
   model, Kafka and database timestamps.
6. Record coverage, cadence, retention, entitlement and approved downstream simulation or
   research uses before promoting any dataset.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
