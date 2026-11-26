# ClickHouse database `fads`

Status: the schema on this page is **reported** from internal documentation;
it has not been observed from ClickHouse.

## Evidence and restricted-data boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-03-16. No database query was run. Document-author identities and
all row examples were intentionally omitted. Physical DDL, cluster placement,
access, ownership, keys, coverage, freshness, retention and approved consumers
remain unresolved.

`account` is a client account identifier; `sender`, `receiver`, `tier` and
message/order metadata may reveal client connectivity and segmentation. Store
schema metadata only. Row samples, values, cardinalities, joins or exports
require explicit owner/privacy/security authorization, minimization/redaction
and output review.

## `fads.t_order_book_flat`

Reported purpose: horizontal FADS order book with 50 price levels.

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol LowCardinality(String) [+]
state Enum('RESET'=0,'SET'=1) [+]
type Enum('SPOT'=0,'FORWARD'=1,'SWAP'=2) [+]
capture_time DateTime64 [+]
sending_time DateTime64 [+]
settlement_date Date32
sender String
receiver String [+]
account String
tier String
tenor String
security_type String [+]
reset_reason String [+]
seq_num UInt64 [+]
kafka_offset UInt64 [+]
bid_size_1..50 Decimal64(2)
bid_price_1..50 Decimal64(6)
ask_price_1..50 Decimal64(6)
ask_size_1..50 Decimal64(2)
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

The source `+` marker is retained as reported requiredness and is not treated
as verified physical nullability.

## Reported semantics

- `time` is tick time and is described as transaction-recording time in FADS.
- `sending_time` is transmission time from EFX.
- `capture_time` is collector packet capture time.
- `reader_write_db_time` is collector/database-send time.
- `write_time` is ClickHouse write time.
- `symbol` is a currency pair in `CCY1/CCY2` form.
- `state` distinguishes book installation from reset; `reset_reason` records
  the reset cause.
- `settlement_date` is contract value/delivery date and for swaps refers to the
  near leg.
- `seq_num` is position within the current dataset/book.
- prices use scale six; sizes use scale two.

## Contract cautions

- `time` is a FADS system timestamp, not clearly exchange/venue event time.
- `sending_time` is described as coming from EFX despite the table being in
  FADS; clock domain and causal ordering require verification.
- `kafka_offset` lacks topic and partition, so it is not a globally unique
  Kafka position.
- `seq_num` is described as a position inside a current book, not a monotonic
  message sequence; its reset/grouping key is absent.
- Reset processing, whether level values are cleared/NaN/defaulted, and whether
  a RESET row carries a full book are not documented.
- `sender` is mapped to source field `SYMBOL`, as are some tier/tenor labels in
  the supplied page; these mappings may be copied or misaligned.
- The relation between `type` and `security_type`, and the product-specific
  meaning of `tenor`/`settlement_date`, is not defined.
- No far-leg value date is present despite SWAP support.
- Account maximum length is described as 12 characters, but the physical type
  is reported simply as `String`.
- Grain and uniqueness are unresolved: a candidate identity may involve
  sender/receiver/account/symbol/tier/tenor/type/time/sequence, but must not be
  inferred without DDL and producer confirmation.

## Verification priorities

1. Obtain owner/privacy/security approval before any row-level inspection;
   initial verification is metadata-only.
2. Confirm physical types, nullability, engine, keys, TTL and distributed/local
   topology with bounded DDL queries.
3. Establish exact grain, snapshot/sequence grouping, reset behavior,
   duplicate/correction rules and current-book reconstruction.
4. Record timezone/precision and causal ordering for EFX send, FADS event,
   collector capture, database send and ClickHouse write times.
5. Add Kafka topic/partition identity or explicitly prohibit offset-based joins.
6. Verify sender/receiver/tier/tenor upstream mappings and SPOT/FORWARD/SWAP
   value-date semantics without exposing client/account values.
7. Establish coverage, cadence, retention, entitlements and approved aggregate
   use before downstream research or simulation integration.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
