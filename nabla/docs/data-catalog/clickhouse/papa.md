# ClickHouse database `papa`

Status: both schemas are **reported** from internal documentation; neither has
been observed from ClickHouse.

## Evidence and restricted-data boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-02-27. No database query was run. Document-author identities and
all row values were intentionally omitted. Physical DDL, cluster placement,
access, ownership, engines, keys, coverage, freshness, retention and approved
consumers remain unresolved.

Algorithm and instance identifiers, order IDs, trader-related identity, PnL,
positions, prices and order-flow metrics are confidential trading/behavioral
data. Store schema metadata only. Row samples, values, cardinalities, joins,
rankings or aggregates require explicit platform/data-owner, security and
privacy authorization, purpose limitation and output review.

PAPA is reported as Perspective Algo Platform Advanced, an execution platform
for trading algorithms.

## `papa.t_profit_loss`

Reported purpose: algorithm performance metrics.

```text
ulid FixedString(26) [+]
time DateTime64(6,'Europe/Moscow') [+]
record_id String [+]
algo_id String [+]
instance_id String [+]
symbol String [-]
pnl Decimal64(10) [-]
avg_buy_price Decimal64(5) [-]
avg_sell_price Decimal64(5) [-]
total_bought Int64 [-]
total_sold Int64 [-]
net Int64 [-]
net_amount Decimal64(14) [-]
delta_bought Decimal64(10) [-]
delta_sold Decimal64(10) [-]
delta_net Decimal64(10) [-]
write_time DateTime64(6,'Europe/Moscow') [+]
```

Reported meanings:

- `time` is the record timestamp from Kafka, not explicitly algorithm event or
  metric-calculation time;
- `record_id` is automatically assigned when the record is written to Kafka;
- `pnl` is algorithm profit/loss;
- `total_bought`/`total_sold` are total instrument quantities;
- `net` is their difference and `net_amount` the monetary difference;
- delta fields describe buys, sells and net at a specified price, but no price
  key or formula appears in the schema.

Currency, instrument unit/lot, realized versus unrealized PnL, fees, valuation
price, aggregation window, reset boundary and correction behavior are absent.
`record_id` uniqueness scope and Kafka topic/partition identity are unknown.
The table cannot yet support comparable algorithm performance metrics.

## `papa.t_algo_price`

Reported purpose: quoting-order events produced by PAPA.

```text
ulid FixedString(26) [+]
time DateTime64(9,'Europe/Moscow') [+]
cl_ord_id String [+]
algo_id String [+]
ord_type LowCardinality(String) [+]
class_code LowCardinality(String) [+]
buy_sell_flag Enum('BUY'=0,'SELL'=1) [+]
isin String [+]
cfi String [-]
price Decimal64(6) [+]
duty_trader String [+]
seq_num UInt32 [-]
kafka_time DateTime64 [+]
write_time DateTime64 [+]
```

`time` is source-system event time with nanosecond scale. `ord_type` values are
reported as `D` for placing and `F` for removing a quote. `cl_ord_id` is the
PAPA quote-order ID; `seq_num` is described as a unique source-system record
ID, but its scope/reset behavior is absent. `kafka_time` is ClickHouse-Kafka
connector processing time in MSK; timezone/precision for its physical type and
for `write_time` are not explicit.

`duty_trader` is described identically to `algo_id` as the quoting algorithm
identifier. The name instead suggests a trader role, so its true semantics and
personal-data classification require owner/DDL verification. Do not use or
sample it until resolved.

## Cross-table and lifecycle cautions

- `algo_id` may join price/order activity to PnL, but uniqueness, versioning and
  cross-table namespace are not established.
- `instance_id` exists only in PnL, so multiple running instances may be merged
  if analysis groups by `algo_id` alone.
- A placement/removal pair requires lifecycle ordering and duplicate/correction
  rules; `ord_type`, `cl_ord_id`, `seq_num` and timestamps are insufficiently
  specified for reconstruction.
- `BUY=0`/`SELL=1` is explicit here and must not be combined with FIX or other
  EFX side encodings without mapping.
- `class_code` is called a board/class code; canonical venue/board reference is
  absent.
- `price` storage scale does not establish tick size, quote currency or unit.
- No quantity appears in `t_algo_price`, so it is not a complete order or quote
  contract.

## Verification priorities

1. Obtain PAPA/data-owner, security and privacy approval before any value-level
   query; initial verification is metadata-only.
2. Confirm physical types, nullability, engines, keys, partitions, TTL and
   distributed/local topology.
3. Define PnL grain/window, currency, fee/valuation inputs, reset/revision rules
   and realized/unrealized treatment.
4. Establish event lifecycle for quote placement/removal and exact uniqueness/
   ordering of `record_id`, `cl_ord_id` and `seq_num`.
5. Resolve `duty_trader` semantics before classifying or exposing it.
6. Record clock domains and causal ordering for source event, Kafka record/
   connector and ClickHouse write times.
7. Verify `algo_id`/`instance_id` linkage, instrument/board reference and
   approved aggregate-only downstream research or simulation use.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
