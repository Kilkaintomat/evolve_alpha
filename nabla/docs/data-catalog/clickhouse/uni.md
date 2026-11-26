# ClickHouse database `uni`

Status: the `t_best_price` schema is **reported** from internal documentation;
it has not been observed from ClickHouse. Bloomberg entitlement and downstream
use rights are unresolved.

## Evidence and entitlement boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-08-11. No database query was run. Author identity is intentionally
omitted. Cluster placement, physical DDL, access, population and freshness are
unresolved.

The source says B-PIPE provides access to market data available through the
Bloomberg Terminal. This is a source-system description, not evidence that a
specific user, project or environment is entitled to consume, persist,
redistribute or create derived data from every value in this table.

Before research, simulation, model training, export, redistribution or
publication, confirm the applicable Bloomberg agreement, B-PIPE entitlements,
per-user/application permissions and derived-data restrictions with the
responsible data owner/licensing function.

This page records a governance gate; it is not legal advice or an independent
statement of Bloomberg's current terms.

## `uni.t_best_price`

| Column | Reported type | Marker | Source field | Reported meaning |
|---|---|---:|---|---|
| `ulid` | `FixedString(26)` | `+` | — | Entity identifier |
| `time` | `DateTime64` | `+` | `LAST_PRICE_TIME_TODAY_REALTIME###MS` | Effective timestamp for the described price state |
| `symbol` | `String` | `+` | `SYMBOL` | Instrument; described as symbol text after `/UNI.` |
| `last_price` | `Decimal64(2)` | `+` | `LAST_PRICE` | Last price |
| `ask_price` | `Decimal64(2)` | `+` | `ASK` | Best ask |
| `bid_price` | `Decimal64(2)` | `+` | `BID` | Best bid |
| `mid_price` | `Decimal64(2)` | `+` | `MID` | Mid price |
| `upd_id` | `Int64` | `+` | `UPDID` | Update code in `HW` |
| `capture_time` | `DateTime64` | `+` | — | Service capture time |
| `reader_write_db_time` | `DateTime64` | `+` | — | Time sent to database |
| `write_time` | `DateTime64` | `+` | — | ClickHouse write time |

`[+]` reproduces the source marker; its physical null/default meaning is not
verified. `DateTime64` precision and timezone are not stated.

## Contract cautions

- There are no bid/ask sizes, depth, venue, quote condition or market-status
  fields. Despite the name, this is last/BBO/mid price state rather than a
  complete order book.
- `mid_price` is vendor-supplied. Do not assume it equals exactly
  `(bid_price + ask_price) / 2`; crossed/one-sided/stale quotes, rounding and
  vendor rules are unresolved.
- All price fields are `Decimal64(2)`. Adequacy depends on instrument currency,
  quote units and tick precision; two decimals may round or sentinel-encode
  some asset classes.
- The source says `symbol` is the symbol after `/UNI.`, but does not establish
  the prefix-removal rule, Bloomberg yellow key, exchange/venue, currency or a
  stable canonical identifier.
- `time` is sourced from `LAST_PRICE_TIME_TODAY_REALTIME###MS`, but the meaning
  of `TODAY`, timezone, date rollover and whether the field applies equally to
  last/bid/ask/mid are unresolved.
- `upd_id` ordering scope and the system represented by `HW` are unknown.
- With no explicit delete/status field, correction, stale-value and end-of-day
  behavior require observation.

## Point-in-time boundary

Do not backdate availability to `time`. A defensible as-of contract must first
establish vendor timestamp semantics and use the earliest relevant capture or
write observation. It must also define update ordering, same-timestamp
duplicates, daily rollover, stale quotes and missing sides.

## Verification priorities

1. Establish licensing/entitlement and approved consumers before querying
   values or using them in research/simulation.
2. Run bounded metadata-only `DESCRIBE TABLE`/`SHOW CREATE TABLE` to verify
   type precision/timezone, defaults, engine, keys, partitioning and TTL.
3. Obtain the canonical Bloomberg-to-`symbol` mapping, venue/currency/unit and
   price precision contract without storing restricted mapping payload here.
4. Qualify `MID`, timestamp and `UPDID` semantics with the source owner.
5. Only after entitlement, observe bounded symbol/date coverage, duplicates,
   missing/sentinel behavior and capture/write latency aggregates.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
