# ClickHouse database `sbertrade`

Status: all five tables and eight parameterized views are **reported** from
internal documentation; none has been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-09-23. No database query was run. Document-author identities,
example instrument/session values and query literals were intentionally
omitted. Physical DDL, dependencies, cluster placement, access, ownership,
engines, keys, coverage, freshness, retention and approved consumers remain
unresolved.

The contracts describe trades, order books, instrument reference data and
execution benchmarks. This record is schema-only and does not authorize row
sampling, export, benchmark reproduction or trading use.

## Object index

| Object | Kind | Reported purpose / selector |
|---|---|---|
| `t_trade` | table | trades; FIX `MsgType='W'`, `MDEntryType='2'` |
| `t_statistic` | table | daily statistics/closing price; FIX `MsgType='W'`, `MDEntryType='5'` |
| `t_security_definition` | table | instrument definitions; FIX `MsgType='y'` |
| `t_order_book_wide` | table | vertical order-book snapshot; FIX `MsgType='V'` |
| `t_order_book_flat` | table | horizontal ten-level order-book snapshot; FIX `MsgType='V'` |
| `vw_twap` | parameterized view | trade TWAP |
| `vw_vwap` | parameterized view | trade VWAP |
| `vw_ob_vwap_volume` | parameterized view | book VWAP capped by lot volume |
| `vw_ob_vwap_volume_run_aggr` | parameterized view | volume-capped book VWAP over all book data |
| `vw_ob_vwap_level` | parameterized view | book VWAP capped by level count |
| `vw_ob_vwap_level_run_aggr` | parameterized view | level-capped book VWAP over all book data |
| `vw_ob_vwap_volume_level` | parameterized view | book VWAP capped by volume and level |
| `vw_ob_vwap_volume_level_run_aggr` | parameterized view | combined-cap VWAP over all book data |

## Reported table schemas

### `t_trade`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol String [+]
price Decimal64(6) [+]
entry_type String [+]                 -- reported domain: 2 = trade
size Int64 [+]
yield Decimal64(6)
yield_calc_date Date32
trd_session_id LowCardinality(String) [+]
trd_session String
capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

`time` is described only as transaction-recording time in the source system.
`size` is described as order volume in lots, including visible iceberg volume,
although the object is a trade table; this apparent copied description requires
verification. Trade ID, side, aggressor, correction/cancel status and source
sequence are not documented.

### `t_statistic`

The reported columns match `t_trade`. `entry_type='5'` means closing price, and
the source says the query should be performed once daily. `price`, `size`,
`yield`, `yield_calc_date` and `trd_session` have no `+` marker. The trade-price
and order-volume descriptions appear copied into this statistic contract;
statistic date, official-status and revision rules are absent.

### `t_security_definition`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol String [+]
security_id String [+]
security_id_source String [+]
security_desc String [+]
cfi_code String [+]
long_name_eng String
security_type String [+]              -- CS, PS, CORP, EUCORP reported
currency String [+]
settl_currency String [+]
round_lot Decimal64(6) [+]
trd_session_id LowCardinality(String) [+]
min_trade_vol Decimal64(6) [+]
settlment_date Date32
accrued_interest Decimal64(6)
face_value Decimal64(6)
min_price_increment Decimal64(6) [+]
min_price_increment_amount Decimal64(6) [+]
instr_attrib_type Int32
instr_attrib_value String
settl_type Int64 [+]
capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

The spelling `settlment_date` is retained exactly as reported. The stray
“5 – closing price” line under `security_desc` appears unrelated. Effective
intervals, deletion/status markers, attribute multiplicity and the relationship
between `symbol`, `security_id`, session and settlement type are not defined.

### `t_order_book_wide`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol String [+]
trd_session_id LowCardinality(String) [+]
state Enum('RESET'=0,'SET'=1) [+]
level UInt16 [+]
bid_yield Decimal64(6)
bid_size Decimal64(2)
bid_price Decimal64(6)
ask_price Decimal64(6)
ask_size Decimal64(2)
ask_yield Decimal64(6)
settl_type String
capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

The page calls this a vertical currency-section snapshot. It does not define
snapshot grouping, maximum depth, whether each row contains both sides, level
numbering, reset payload scope or settlement-type partitioning.

### `t_order_book_flat`

```text
ulid FixedString(26) [+]
time DateTime64 [+]
symbol String [+]
trd_session_id LowCardinality(String) [+]
state Enum('RESET'=0,'SET'=1) [+]
bid_size_1..10 Decimal64(2)
bid_price_1..10 Decimal64(6)
bid_yield_1..10 Decimal64(6)
ask_yield_1..10 Decimal64(6)
ask_price_1..10 Decimal64(6)
ask_size_1..10 Decimal64(2)
sending_time DateTime64 [+]
capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]
collector_calculation_time DateTime64 [+]
collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]
reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

The field ranges above are an explicit compact transcription of the stated
ten-level shape and require DDL verification. In the supplied page, the final
yield fields are again named `bid_yield_1` and `ask_yield_1`, while several
level-10 price/size descriptions say “50th level.” These conflicts are not
silently resolved. `time` is specifically described here as MOEX transaction
recording time, unlike the less-specific wording on other objects.

## Reported parameterized-view contracts

`vw_twap` and `vw_vwap` return:

```text
time DateTime64 [+]                    -- interval start
value Float64 [+]
```

Both report parameters `start_time DateTime64`, `end_time String`,
`bucket_interval Int32`, `units String`, `symbol String` and
`trd_session_id String`. Units are `second`, `minute` or `day`. The source says
`bucket_interval > 0`, but also instructs callers to use zero with empty units
for one result over the full range; endpoint inclusion and timezone are absent.

The six order-book VWAP views return interval `time DateTime64`,
`ask_value Float64` and `bid_value Float64`. Their reported parameter families
are:

| Family | Bucket parameters | Depth constraint |
|---|---|---|
| `vw_ob_vwap_volume` | `bucket_interval`, `units` | `max_depth_shares Int32` |
| `vw_ob_vwap_volume_run_aggr` | none | `max_depth_shares Int32` |
| `vw_ob_vwap_level` | `bucket_interval`, `units` | `max_level Int32` |
| `vw_ob_vwap_level_run_aggr` | none | `max_level Int32` |
| `vw_ob_vwap_volume_level` | `bucket_interval`, `units` | both constraints |
| `vw_ob_vwap_volume_level_run_aggr` | none | both constraints |

All six also report `start_time DateTime64`, `end_time String`, `symbol String`
and `trd_session_id String`. The examples instead use `datestart`/`dateend` for
all order-book views. The volume running-aggregate example calls
`vw_ob_vwap_run_aggr`, not the documented `vw_ob_vwap_volume_run_aggr`.

## Contract cautions

- `+`/blank source markers are reported requiredness, not verified physical
  nullability.
- No timestamp precision or timezone is shown; causal ordering across source,
  collector, reader and database clocks is unverified.
- The source alternates among currency-section wording, stock/bond security
  types and a stock-like view example; actual market/instrument scope is
  unresolved.
- The two `MsgType='W'` contracts do not document message identity,
  duplicate/correction handling or source sequence.
- TWAP/VWAP formulas, price/size sources, weighting, zero-volume behavior,
  boundary inclusion, gap handling, reset treatment and settlement filtering
  are undocumented.
- `Float64` benchmark outputs may not preserve the source decimal scale; no
  rounding contract is provided.
- “Run aggregate over all book data” has no precise interval/state semantics.

## Verification priorities

1. Metadata-only DDL and view definitions for exact names, types, nullability,
   engines, keys, parameters and dependencies.
2. Resolve the flat-book 10/50 and yield-field conflicts, spelling of
   `settlment_date`, and view parameter/name mismatches.
3. Establish table grain, FIX session/message identity, reset/snapshot rules,
   corrections and point-in-time reconstruction.
4. Establish clock domains, timestamp precision/timezones and causal ordering.
5. Define benchmark formulas, interval boundaries, market/session filters,
   settlement dimensions, lot/price/yield units and rounding.
6. Record coverage, retention, owner and approved aggregate-only research or
   simulation use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
