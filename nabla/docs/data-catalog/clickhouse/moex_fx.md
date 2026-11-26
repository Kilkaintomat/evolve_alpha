# ClickHouse database `moex_fx`

Status: all definitions on this page are **reported** from internal
documentation and have not been observed from ClickHouse.

## Evidence boundary and notation

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-11-14. No database query was run. Author identity is intentionally
omitted. Cluster placement, physical DDL, current population, access and
freshness are unresolved.

`[+]` reproduces the source marker. Absence of that marker is not interpreted
as nullable. Unparameterized `DateTime64` and `Enum` require physical schema
inspection for precision, timezone and enum mappings.

The source describes the MOEX FX market and mentions CNY/RUB fixing. Its listed
currency universe is a documentation snapshot, not a current coverage claim.

## Shared feed semantics

Common fields across live tables:

| Column | Reported meaning |
|---|---|
| `time DateTime64` | tick timestamp / transaction-recording time in MOEX |
| `trd_session_id String` | market trading mode, used as SECBOARD |
| `seq_num UInt32` | per-feed update sequence |
| `rpt_seq UInt32` | instrument update number / last incremental refresh included in a snapshot |
| `sending_time DateTime64` | exchange packet send time |
| `capture_time DateTime64` | collector packet capture time |
| `collector_decode_time DateTime64` | packet sent to decoder |
| `collector_queue_time DateTime64` | packet placed in queue |
| `collector_sending_time DateTime64` | collector sends data for persistence |
| `reader_capture_time DateTime64` | loader captures data |
| `reader_write_db_time DateTime64` | loader sends data to database |

No `write_time` is listed in this batch.

Reported trading-period domain for `trd_session`/`trd_session_sub_id`:

| Value | Meaning |
|---|---|
| `NA`, `O`, `C`, `N` | no trading, opening, closing, normal trading |
| `L`, `I`, `D`, `E`, `S` | closing auction, discrete auction, large-block auction, post-closing-auction-price period, opening auction |
| `A`, `a`, `b`, `p` | order collection, matching, registry formation/locked orders, parallel collection and execution |

`no_trd_session`: `1` main, `2` additional, `3` daily totals, `0` morning.
`security_statistics='Y'` marks main-session statistics. `md_update_action` is
reported as `ADD`, `UPDATE`, `DELETE`.

## Object index

| Object | Reported purpose / boundary |
|---|---|
| `t_order` | live FX orders |
| `t_trade` | live FX trades |
| `t_statistics` | calculated market statistics |
| `t_fixing` | FX fixing values |
| `t_security_status` | instrument trading status |
| `t_trading_session_status` | connection/session events |
| `t_security_definition` | instrument reference/static data |
| `t_best_order_book` / `t_order_book` | current-day level-1 book; name conflict in source |
| `t_order_book_wide` | vertical order book |
| `t_order_book_flat` | horizontal 50-level order book |
| `t_full_order_log` | historical full order log |
| `t_full_trade_log` | historical full trade log, reported before 2019-01-01 |
| `t_top_of_the_book` | historical trades and best orders |
| `vw_twap`, `vw_vwap` | parameterized TWAP/VWAP calculations |
| `vw_ob_vwap_*` | depth/level order-book VWAP calculations |

## Live orders and trades

### `t_order`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
order_id UInt64 [+]; price Decimal64(6) [+]; entry_type Enum [+]; size Int64
order_status FixedString(1); trd_session_id String [+]; trd_session String [+]
no_trd_session String; security_statistics String; md_update_action Enum [+]
seq_num UInt32 [+]; rpt_seq UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`entry_type`: `BUY`/`SELL`. `order_status`: `O` active, `T` activation time not
reached. Crucially, live `order_id` is the MDEntry message identifier for a new
order; it is **not** linked to the exchange's order number. New values increase
monotonically but not necessarily by one.

The physical type is reported as `UInt64`, although the description calls the
identifier a string; this is another verification item.

The source says `size` is instrument units for FIX entry types `A`/`B` and lots
for other types. Mapping that statement to the documented BUY/SELL enum needs
verification.

### `t_trade`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trade_id UInt64 [+]; aggressor_side Enum [+]; price Decimal64(6) [+]
entry_type String [+]; size Int64 [+]; trade_value Decimal64(6) [+]
ref_order_id UInt64; settl_date Date32; settl_type String
price_repo Decimal64(6); price_type Int32; repo_to_px Decimal64(6)
buy_back_px Decimal64(6); buy_back_date Date32
trd_session_id String [+]; trd_session String [+]; no_trd_session String
security_statistics String; seq_num UInt32 [+]; rpt_seq UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`trade_id` is the exchange deal number for the trade channel. `ref_order_id`
references the passive live order and is unique only within instrument and
trading session. `aggressor_side` is reported as `BUY`/`SELL`, but the supplied
prose describing the passive counterpart is ambiguous; verify before signing
trades.

`settl_type` is tenor-like: `T1=TOM`, `T2=SP`, `F3M=3M`. Repo-specific fields
include rate, price type, second-leg amount, buy-back amount and date.

## Statistics and fixing

### `t_statistics`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
entry_id UInt64; entry_type String [+]; price Decimal64(6); size Decimal64(2)
trade_value Decimal64(6); total_num_of_trade Int32; quote_condition String
trade_condition String; net_chg_prev_day Decimal64(6)
chg_from_wa_price Decimal64(6); settl_date Date32; settl_type String
settl_date2 Date32; offer_nb_or Int32; bid_nb_or Int32
bid_market_size Int64; ask_market_size Int64; open_close_settl_flag String
cx_flag Boolean; start_time String; trd_session_id String [+]
trd_session String; no_trd_session String; security_statistics String
md_update_action Enum [+]; seq_num UInt32 [+]; rpt_seq UInt32 [+]
pml_upper_limit Decimal64(6); pml_lower_limit Decimal64(6)
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Reported `entry_type` domain:

| Values | Meaning |
|---|---|
| `0`, `1`, `2` | bid, ask, last trade |
| `4`, `5`, `7`, `8`, `9` | open/first, prior-day close/last, high, low, weighted average |
| `A`, `B` | imbalance, trade volume |
| `N`, `O` | maximum bid, minimum ask during main/additional session |
| `Q`, `W`, `c` | closing-auction price, opening/closing-auction price, auction volume |
| `e`, `f`, `g` | unsecured-trading prohibition, buy/sell market order in auction |
| `h`, `k` | pre-trading and post-trading price |
| `i`, `j` | demand and supply |
| `l`, `m`, `p`, `q`, `r` | market price 2, market price, official current, recognized/fixing quote, official close |
| `v`, `w` | aggregate bid and offer |
| `s`, `x` | large-block auction price and volume |
| `y`, `u`, `z`, `G` | accrued coupon income, duration, all trades, order-price limits |

`trade_condition`: `R` opening, `AJ` official closing, `98` minimum, `99`
maximum. `open_close_settl_flag`: `4` prior trading day, `5` NFA price.
`cx_flag` is the unsecured-trading prohibition boolean. `start_time` is the
auction start time for large-block and discrete auctions.

The table mixes prices, quantities, counts, flags and other statistics across
one `entry_type` domain. Consumers must define valid value columns and units per
type rather than assuming `price` always contains a price.

`pml_upper_limit` and `pml_lower_limit` are annotated “from 2025-12-08”, later
than the page edit date 2025-11-14. Their presence at that snapshot is
unresolved.

### `t_fixing`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
entry_type String [+]; price Decimal64(6) [+]; trade_value Decimal64(6)
trade_condition String; trd_session_id String [+]; security_statistics String
md_update_action Enum [+]; seq_num UInt32 [+]; rpt_seq UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`entry_type='3'` denotes an index/fixing list. The same documented
`trade_condition` values apply. Symbol universe, calculation methodology,
publication schedule and whether all rows are official fixings are unresolved.

## Instrument and session state

### `t_security_status`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
status Int32 [+]; trd_session_id String [+]; trd_session String [+]
auction_indicator Bool; seq_num UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Reported status values: `18` no trading/closed (duplicated labels), `118`
opening period, `103` closing period, `2` interruption, `17` normal trading,
`102` closing auction, `106` large-block auction, `107` discrete auction,
`119` opening auction, `120` trading at closing-auction price. The first status
section truncates the description for `120`; the fuller text comes from the
same page's security-definition section.

`auction_indicator` signals a primary-placement auction, which the source says
is not currently published in the feeds.

### `t_trading_session_status`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; trd_session_id String [+]
trd_session_status Int32 [+]; text String; stream_type String [+]
seq_num UInt32 [+]; sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Status domain: `100` connected, `101` lost, `102` restored without restart,
`103` restored after trading-system restart, `105`/`106` main session
start/end, `107`/`108` additional session start/end, `109` trading-day end,
`110` other, `111`/`112` morning session start/end. `stream_type`: `OLR`
orders, `TRL` trades, `MSR` statistics, `ISF` instrument definitions.

Free-form `text` is data payload and outside inventory scope.

### `t_security_definition`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
product Int32; security_id String; security_id_source String
evening_session FixedString(1); morning_session FixedString(1)
asset FixedString(12); cfi_code String; security_type String; settl_date Date32
security_desc String; encoded_security_desc String; instr_attrib_type Int32
instr_attrib_value String; currency String; settl_currency String
round_lot Decimal64(6); lot_divider Int32; security_trd_status Int32
encoded_short_security_desc String; market_code String
min_price_increment Decimal64(6); face_value Decimal64(6)
base_swap_price Decimal64(6); price_type Int32; repo_to_px Decimal64(6)
buy_back_px Decimal64(6); buy_back_date Data32; quote_text String
trd_session_id String [+]; trd_session_sub_id String; seq_num UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Important domains and units:

- `security_id_source='4'`: ISIN;
- `evening_session`/`morning_session`: `Y` allowed, `N` not held;
- `security_type` includes `FOR` currency contract plus a broad set of equity,
  bond, fund, receipt, basket, structured and other instrument codes;
- `instr_attrib_type`: `8` coupon period, `27` price decimal places;
- `round_lot` is standard-lot quantity; `lot_divider` permits trading fractions
  of a standard lot, e.g. 1/100;
- `currency` is nominal currency; `settl_currency` is settlement currency;
- `base_swap_price` is the base FX rate for swap instruments.

The source type `Data32` for `buy_back_date` is preserved; it may be a typo for
`Date32`, but must be verified. The status domain matches `t_security_status`.

## Order books

### `t_best_order_book` / `t_order_book` name conflict

The heading says `moex_fx.t_best_order_book`, while the schema line says
`moex_fx.t_order_book`. Reported as the current-day level-1 book:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trd_session_id String [+]; bid_size Int64; bid_price Decimal64(6)
ask_price Decimal64(6); ask_size Int64
```

Do not hard-code either object name until system-catalog verification.

### `t_order_book_wide`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trd_session_id String [+]; level UInt16 [+]
bid_size Int64; bid_price Decimal64(6); ask_price Decimal64(6); ask_size Int64
collector_calculation_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

### `t_order_book_flat`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trd_session_id String [+]
bid_size_{1..50} Int64; bid_price_{1..50} Decimal64(6)
ask_price_{1..50} Decimal64(6); ask_size_{1..50} Int64
collector_calculation_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

The source uses an ellipsis for intermediate levels; expand and verify with
`DESCRIBE TABLE`.

## Historical logs

### `t_full_order_log`

Reported type A archives: `OrderLog<date>.7z`.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
order_id UInt64 [+]; price Decimal64(6) [+]; entry_type Enum [+]
size Int64 [+]; action UInt32 [+]; seq_num UInt32 [+]
trade_id UInt64; trade_price Decimal64(6)
```

`entry_type`: `BUY`/`SELL`. `action`: `0` cancellation, `1` placement, `2`
trade. `size` is visible placed size for `1`, trade size for `2`, and remaining
visible size for `0`. Trade fields are populated only for `action=2`.

Unlike live `t_order.order_id`, historical `order_id` is described as an
exchange identifier, although the source calls it a “deal number”; exact
identity and session uniqueness require verification.

Reported source timestamp precision changes in March 2016: milliseconds before
then, microseconds from March 2016.

### `t_full_trade_log`

Reported type A archives: `TradeLog<date>.7z`, data before 2019-01-01.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trade_id UInt64 [+]; price Decimal64(6) [+]; buy_order_no UInt64 [+]
size Int64 [+]; sell_order_no UInt64 [+]
```

The same historical timestamp precision boundary is reported.

### `t_top_of_the_book`

Reported type B source: `OrderLog<date>.7z`.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
price Decimal64(6) [+]; entry_type Enum [+]; size Int64 [+]; trade_id UInt64
```

`entry_type`: `BUY`/`SELL`. How trades are distinguished from best-order rows
when `trade_id` is absent/present, and whether null/default sentinels are used,
must be observed.

## Parameterized calculation objects

The source calls these “views” and invokes them with named arguments after the
object name. Exact object type and implementation are unresolved.

Common parameters:

| Parameter | Reported type | Meaning |
|---|---|---|
| `start_time` | `DateTime64` | interval start |
| `end_time` | `String` | interval end, despite datetime-like examples |
| `bucket_interval` | `Int32` | bucket magnitude; documentation both requires `>0` and allows `0` for whole range |
| `units` | `String` | TWAP/VWAP: second/minute/day; order-book family additionally documents millisecond |
| `symbol` | `String` | MOEX SECCODE |
| `trd_session_id` | `String` | market/trading mode, e.g. `CETS` in examples |

### TWAP and trade VWAP

| Object | Output | Parameters |
|---|---|---|
| `vw_twap` | `time DateTime64`, `value Float64` | common bucketed parameters |
| `vw_vwap` | `time DateTime64`, `value Float64` | common bucketed parameters |

Representative reported call shape:

```sql
SELECT *
FROM moex_fx.vw_vwap(
  bucket_interval=1,
  units='second',
  symbol='USD000UTSTOM',
  trd_session_id='CETS',
  start_time='2024-01-12 06:49:00.000',
  end_time='2024-01-12 10:00:00.000'
)
```

### Order-book VWAP family

All outputs use `time DateTime64` and `Float64` bid/ask values.

| Object | Value pairs | Additional parameters | Buckets |
|---|---:|---|---|
| `vw_ob_vwap_volume` | 1 | `max_depth_shares` | yes |
| `vw_ob_vwap_volume_run_aggr` | 1 | `max_depth_shares` | no |
| `vw_ob_vwap_level` | 1 | `max_level` | yes |
| `vw_ob_vwap_level_run_aggr` | 1 | `max_level` | no |
| `vw_ob_vwap_volume_level` | 1 | `max_depth_shares`, `max_level` | yes |
| `vw_ob_vwap_volume_level_run_aggr` | 1 | `max_depth_shares`, `max_level` | no |
| `vw_two_ob_vwap_volume` | 2 | `max_depth_shares`, `max_depth_shares2` | yes |
| `vw_three_ob_vwap_volume` | 3 | `max_depth_shares{,2,3}` | yes |
| `vw_four_ob_vwap_volume` | 4 | `max_depth_shares{,2,3,4}` | yes |
| `vw_five_ob_vwap_volume` | 5 | `max_depth_shares{,2,3,4,5}` | yes |
| `vw_three_ob_vwap_volume_run_aggr` | 3 | `max_depth_shares{,2,3}` | no |

Depth parameters are reported in lots. Bucketed variants add
`bucket_interval` and `units`; every object also takes `symbol`,
`trd_session_id`, `start_time`, `end_time`.

## Verification priorities

1. Resolve the level-1 object name: `t_best_order_book` or `t_order_book`.
2. Run bounded `DESCRIBE TABLE`/`SHOW CREATE TABLE` for selected high-value
   objects to resolve types, enums, markers, keys, `Data32` and DDL.
3. Establish timezone and precision for live `DateTime64`; verify the historical
   March-2016 precision boundary.
4. Confirm whether `pml_*` fields exist and when they became populated.
5. Establish sequence reset scopes, natural keys, duplicate/correction rules,
   session identity and aggressor-side semantics.
6. Observe coverage and retention, especially the current-day level-1 book and
   historical trade-log cutoff.
7. Verify one parameterized calculation on one symbol, board and short interval
   before research use.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
