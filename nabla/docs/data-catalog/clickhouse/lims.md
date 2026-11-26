# ClickHouse database `lims`

Status: the schema on this page is **reported** from internal documentation;
it has not been observed from ClickHouse.

## Evidence and restricted-data boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-05-20. No database query was run. Document-author identity and all
row values were intentionally omitted. Physical DDL, cluster placement, access,
ownership, keys, coverage, freshness, retention and approved consumers remain
unresolved.

Books, desks, legal entities, positions, trade types and transaction origins
are confidential risk/trading data. Store schema metadata only. Row samples,
values, cardinalities, breakdowns, joins or exports require explicit data-owner,
risk/security and privacy authorization, purpose limitation, aggregation/
redaction controls and output review.

## `lims.t_position`

Reported purpose: position records by book, desk, legal entity, date, currency,
trade typology and origin.

```text
ulid FixedString(26) [+]
time DateTime64 [+]
book String [-]
desk String [-]
legal_entity String [-]
book_reg_class String [-]
book_status String [-]
position_date Date32 [-]
amount Decimal64(2) [-]
currency String [-]
trade_type String [-]
origin String [-]
write_time DateTime64 [+]
```

Source `+`/`-` markers are retained as reported requiredness and are not treated
as verified physical nullability.

## Reported semantics and cautions

- `time` is Kafka write time, not position business time or ClickHouse ingest
  time.
- `position_date` is the only reported business-date field.
- `write_time` is ClickHouse write time.
- `amount` has scale two, but sign convention, unit, valuation basis and whether
  it is nominal, cash, risk or accounting position are not stated.
- `currency` does not establish whether `amount` is expressed in instrument,
  settlement, book, reporting or converted currency.
- `trade_type` and `origin` have no domains; they cannot be safely used as
  stable dimensions without reference data and version history.
- Book status and registration class may change over time, but no effective
  interval or reference-table join is supplied.
- Grain is unresolved. The apparent dimensional tuple
  `(position_date, book, desk, legal_entity, currency, trade_type, origin)` is
  only a candidate and must not be assumed unique.
- No event/update timestamp, source record ID, version, correction or deletion
  marker is documented. Selecting latest `time` or `write_time` may not produce
  authoritative end-of-day state.
- Negative/zero positions, netting scope, timezone, reporting cut-off and late
  restatements are undocumented.

## Verification priorities

1. Obtain accountable risk/data-owner and security approval before any row or
   aggregate query; initial verification is metadata-only.
2. Confirm physical types, nullability, engine, keys, partitions, TTL and
   distributed/local topology.
3. Establish exact grain, natural/version key, snapshot versus delta semantics,
   corrections/deletions and authoritative as-of selection.
4. Define amount unit, sign, netting/aggregation scope, currency basis and
   reporting cut-off.
5. Record Kafka topic/partition/source identity and timestamp timezone/
   precision; do not infer business ordering from ingestion clocks.
6. Qualify book/desk/legal-entity reference joins and temporal validity without
   exposing identifiers or positions.
7. Record coverage, cadence, retention and approved aggregate-only downstream simulation or
   research use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
