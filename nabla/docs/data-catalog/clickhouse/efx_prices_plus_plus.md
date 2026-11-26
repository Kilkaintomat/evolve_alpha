# ClickHouse database `efx_prices_plus_plus`

Status: all contracts on this page are **reported** from internal
documentation; none has been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-05-29. No database query was run. Document-author identities and
row examples were intentionally omitted. Physical DDL, object kinds, cluster
placement, access, ownership, retention, coverage, freshness and approved
consumers remain unresolved.

The database contains EFX-generated FX spot and forward-point books, pre-trade
and core prices, provider contributions, tenor-enriched projections and
parameterized access objects. Personal/client price transformations and
provider contribution fields are commercially sensitive business logic. This
inventory records their contract but does not authorize row sampling, export,
redistribution or use outside an approved project.

## Object index

| Reported object | Purpose | Reported shape |
|---|---|---|
| `t_order_book_flat` | trader prices and forward/swap points | horizontal, 20 levels |
| `t_order_book_wide` | same feed | vertical, one row per level |
| `t_pretrade_order_book_flat` | preliminary EFX prices | horizontal, 20 levels |
| `t_core_order_book_flat` | core prices by tier | horizontal, maximum depth not stated |
| `t_core_provider_price_flat` | provider inputs used in core calculation | horizontal, maximum depth not stated |
| `mv_order_book_flat_personal_price` | adjusted personal/client prices | horizontal, up to 8 levels |
| `mv_order_book_flat_with_tenor` | tenor-enriched trader book | horizontal, 50 levels |
| `mv_order_book_wide_with_tenor` | tenor-enriched trader book | vertical |
| `vw_order_book_wide` | parameterized vertical trader prices | vertical |
| `vw_order_book_flat_with_tenor` | parameterized tenor book | horizontal, 20 levels |
| `vw_last_order_book_flat_with_tenor` | last rows by interval | horizontal, 20 levels |
| `vw_order_book_wide_with_tenor` | parameterized tenor book | vertical |
| `vw_last_order_book_wide_with_tenor` | last rows by interval | vertical |

The three `mv_*` labels are retained from section headings. Their actual
ClickHouse object kind is not established by the page.

## Shared trader-book contract

The ordinary and tenor-enriched trader books share these reported fields:

```text
ulid FixedString; time DateTime64; symbol string
state Enum('RESET'=0,'SET'=1)
type Enum('SPOT'=0,'FORWARD'=1,'SWAP'=2)
value_date_near DateTime64; value_date_far DateTime64
global_tradable Bool; global_indicative Bool; tier string; rate_id String
```

Horizontal forms repeat `bid_size_N`, `bid_price_N`, `bid_tradable_N`,
`bid_indicative_N` and the corresponding ask fields. `t_order_book_flat` is
reported through level 20; `mv_order_book_flat_with_tenor` through level 50;
the parameterized flat views through level 20. The base flat table reports
sizes as `Int64`, while the tenor materialization and views report `Decimal`.
Vertical forms use `bid_size`, `bid_price`, `ask_size`, `ask_price`, `level
UInt32` and per-side tradable/indicative flags.

Base tables also report `capture_time`, `reader_write_db_time` and
`write_time` as `DateTime64`. `capture_time` is collector capture,
`reader_write_db_time` is database-send time and `write_time` is ClickHouse
write time. Timezone and precision are absent in these sections.

### State and classification cautions

- Reset is described through NaN prices and zero sizes for snapshot variants;
  the source writes `BID_SIZE = O` in two formulas, an apparent letter-O typo.
- The upstream `type` field is said to be absent. The documented derivation is
  `TENOR LIKE '%PTS%'` -> `FORWARD`, otherwise `SPOT`, with no swaps. This does
  not by itself justify interpreting the declared `SWAP` enum value.
- `value_date_far` is said to be populated for forward points on swaps while
  the same page says swaps do not occur; this is unresolved.
- `tradable=true, indicative=true` is described as visible but not tradable;
  `false,false` as neither. The `false,true` combination is undocumented.
- Old spot tiers are `TRADER1`..`TRADER4`; new ones are
  `TRADER5`..`TRADER8`. Forward points use `TRADER` after release 23.5 and may
  lack a tier before it. Release date/version and historical boundaries are
  not supplied.
- New spot `rate_id` values are described as 19-digit timestamps with nine
  fractional-second digits. Forward-point IDs use `fp` plus a sequence and
  are expected to migrate to timestamps. Treat this as a versioned opaque ID,
  not a stable numeric timestamp.

## Base tables

### `t_pretrade_order_book_flat`

```text
ulid FixedString [+]; time DateTime64 [+]; symbol string [+]
tier string [+]; value_date_near DateTime64 [+]
global_tradable Bool [+]; global_indicative Bool [+]; rate_id String [+]
bid_size_1..20 Int64; bid_price_1..20 Decimal
bid_tradable_1..20 Bool; bid_indicative_1..20 Bool
ask_size_1..20 Int64; ask_price_1..20 Decimal
ask_tradable_1..20 Bool; ask_indicative_1..20 Bool
capture_time DateTime64 [+]; reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

The heading says “without tier division,” but the schema contains `tier` with
`UNCRCORE1`..`UNCRCORE4`. `global_tradable` and `global_indicative` are shown
with `true` and `false` respectively; whether these are fixed values or examples
is unresolved. `rate_id` is described as the same 19-digit timestamp form.

### `t_core_order_book_flat`

```text
ulid FixedString(26) NOT NULL
time DateTime64(6,'Europe/Moscow') NOT NULL
symbol LowCardinality(String) NOT NULL
tier LowCardinality(String) NOT NULL; rate_id String NOT NULL
max_bid_size Int64; max_ask_size Int64
bid_size_N Int64; bid_price_N Decimal(18,6)
ask_size_N Int64; ask_price_N Decimal(18,6)
capture_time DateTime64(6,'Europe/Moscow') NOT NULL
reader_write_db_time DateTime64(6,'Europe/Moscow') NOT NULL
write_time DateTime64(6,'Europe/Moscow') NOT NULL
```

`time` is EFX++ core-price calculation time. Tiers are `CORE1`..`CORE5`.
`rate_id` is the unique `corePrice` message ID. Both maximum-size fields show
`10000000`, but the page does not distinguish a default from an example.
Maximum level `N` is not stated.

### `t_core_provider_price_flat`

This table adds `provider_name LowCardinality(String) NOT NULL`, `tenor
LowCardinality(String) NOT NULL` and `bqs_id String` to the core identity.
`rate_id` is shared by records from one message/currency pair; `bqs_id` is the
reported provider-calculation identifier. Each level adds provider contribution
and VWAP fields:

```text
bid_provider_amount_N Int64; bid_vwap_price_N Decimal(18,6)
ask_provider_amount_N Int64; ask_vwap_price_N Decimal(18,6)
```

The other identity, price, size and ingestion fields match
`t_core_order_book_flat`; maximum depth is not documented. Provider-level
values must not be used to rank or redistribute liquidity-provider behavior
without explicit authorization.

## Tenor and personal-price objects

`mv_order_book_flat_with_tenor` and `mv_order_book_wide_with_tenor` add `tenor
LowCardinality(String)`, reportedly extracted from `symbol`, to the shared
trader-book contract. The page says they mirror `efx_prices.t_order_book_*`,
not the `efx_prices_plus_plus` base tables; lineage therefore needs physical
verification.

The personal-price section is internally inconsistent: its heading names
`mv_order_book_flat_personal_price`, its schema label names
`vw_order_book_flat_personal_price`, and its example calls
`t_order_book_flat_personal_price`. The canonical physical name and object kind
are unresolved. Reported output includes `ulid`, interval-start `time`,
`symbol`, `state`, `tenor`, near/far value dates, `rate_id`, price transforms
and sizes through level 8.

Reported transformation rules are commercially sensitive and retained only as
contract metadata:

- INY/RUB `TRADER5`, TOD/TOM, level 1: `*_price_alt_import_1 = price * 0.97`;
- CNY/RUB `TRADER5`, TOD/TOM: trader bid `* 0.99`, trader ask `* 0.995`;
- CNY/RUB client bid `* 0.97`, client ask `* 1.0`, through level 8.

The `INY/RUB` symbol may itself be a source typo, but it is not normalized.
Rounding, decimal precision, interval construction, missing-level handling and
effective dates for these rules are not stated.

## Parameterized views

The five `vw_*` objects accept `start_time`, `end_time`, `symbol`, `type` and
`tier`; tenor variants also accept `tenor`. Filter values may be comma-separated
without spaces and an empty string is documented as “all.” The reported `type`
interface accepts names and/or `0/1`, but the mapping is inconsistent with the
declared enum order `SPOT=0`, `FORWARD=1`; verify before use.

The two `vw_last_*` objects additionally accept `bucket_interval Int32` and
`units String`, with units `millisecond`, `second` or `minute`. The page says
`bucket_interval` must be greater than zero, then separately says zero with
empty `units` requests one result for the entire interval. Bucket alignment,
timezone, boundary inclusion and “last” tie-breaking are unresolved.

`vw_order_book_wide` has no documented `tenor` field or filter. The four
`*_with_tenor` views do. All supplied examples were omitted from the repository
because the parameter contract is sufficient and examples do not establish
current availability.

## Source inconsistencies requiring verification

1. `mv_` headings are paired with `t_` or `vw_` schema/example names.
2. `mv_order_book_wide_with_tenor` is followed by the schema label
   `t_order_book_wide`.
3. `mv_order_book_flat_with_tenor` is documented to level 50, while its
   parameterized flat views end at level 20 and describe level-20 fields as
   “level 50.”
4. `ask_size` and `ask_price` in one vertical section are described as bid
   values.
5. Several types omit ClickHouse precision/scale or fixed-string length;
   source `+` markers must not be treated as proven physical nullability.

## Verification priorities

1. Metadata-only `system.tables`, `DESCRIBE TABLE` and `SHOW CREATE TABLE` for
   exact names, object kinds, engines, types, keys, TTL and dependencies.
2. Confirm source lineage and level count for every base, materialized and
   parameterized object.
3. Establish event timezone, timestamp precision, interval boundaries,
   version/correction rules and point-in-time-safe selection.
4. Validate reset detection, enum mapping, tenor extraction, tier history and
   `rate_id` format transitions without exporting row payloads.
5. Obtain data-owner approval for provider contributions and personal/client
   transformations before any bounded value-level checks.
6. Record coverage, cadence, retention, quality controls and approved downstream simulation or
   research uses.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
