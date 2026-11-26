# ClickHouse database `moex_stock`

Status: mixed evidence. An earlier operator check covered an IMOEX smoke on `t_index` (TQBR),
calendar rows in `t_working_days`, and use of `t_order_book_flat` by
the equity book utilities. [Source snapshot](../../references/knowledge-intake.md). The expanded definitions below are **reported** from
internal documentation and have not been physically reconciled.

## Evidence boundary and notation

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-05-21. No new database query was run. Author identity is
intentionally omitted. `[+]` reproduces the source marker; absence is not
treated as physical nullability. Unparameterized `DateTime64` and `Enum`
require verification of precision, timezone and enum mapping.

The source covers MOEX equities/funds and debt-market instruments. Its market,
settlement and product descriptions are documentation context, not proof of
table coverage for every instrument or board.

## Shared live-feed fields

| Column | Reported meaning |
|---|---|
| `time DateTime64` | tick timestamp / transaction-recording time in MOEX |
| `trd_session_id String` | trading mode / SECBOARD |
| `seq_num UInt32` | per-feed instrument update sequence |
| `rpt_seq UInt32` | instrument update / last incremental refresh included in snapshot |
| `sending_time DateTime64` | exchange packet send time |
| `capture_time DateTime64` | collector packet capture time |
| `collector_decode_time DateTime64` | packet sent to decoder |
| `collector_queue_time DateTime64` | packet placed in queue |
| `collector_sending_time DateTime64` | collector sends data for persistence |
| `reader_capture_time DateTime64` | loader captures data |
| `reader_write_db_time DateTime64` | loader sends data to database |

No `write_time` is listed in this batch.

Reported trading-period domain: `NA` none, `O` opening, `C` closing, `N`
normal, `L` closing auction, `I` discrete auction, `D` large-block auction,
`E` closing-auction-price period, `S` opening auction, and `A/a/b/p` for auction
collection, matching, locked registry formation and parallel
collection/execution phases.

`no_trd_session`: `1` main, `2` additional, `3` daily totals, `0` morning.
`security_statistics='Y'` marks main-session statistics. `md_update_action` is
reported as `ADD`, `UPDATE`, `DELETE` in live incremental tables.

## Object index

| Object | Reported purpose / retention |
|---|---|
| `t_order`, `t_trade`, `t_statistics` | live stock-market orders, trades and statistics |
| `t_index` | stock-section indices |
| `t_security_status`, `t_trading_session_status` | instrument and session/connection status |
| `t_security_definition` | instrument reference/static data |
| `t_order_book_flat` | horizontal 50-level book |
| `t_order_book_flat_20` | deduplicated 20-level book; reported 10 calendar days |
| `t_best_order_book` | deduplicated level-1 book; reported 10 calendar days |
| `t_full_order_log` | historical full order log |
| `t_full_trade_log` | historical full trade log; reported before 2019-01-01 |
| `vw_twap`, `vw_vwap` | parameterized TWAP/VWAP |
| `vw_ob_vwap_*` | parameterized book VWAP by depth/level |
| `vw_*order_book_wide*` | current/last vertical books, optionally with yield |

`t_working_days` is known from earlier bounded evidence but is absent from this
documentation batch; its schema remains outside this page.

## Live orders and trades

### `t_order`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
order_id UInt64 [+]; price Decimal64(6); entry_type Enum [+]; size Int64
yield Decimal64(6); order_status FixedString(1); ord_type FixedString(1)
total_volume Decimal64(2); liquidity_type String; trd_session_id String [+]
trd_session String [+]; no_trd_session String
security_statistics FixedString(1); md_update_action Enum [+]
seq_num UInt32 [+]; rpt_seq UInt32 [+]; md_entry_date Date32
trade_session_date Date32
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`entry_type`: `BUY`/`SELL`, including buy/sell market orders during opening or
closing auctions. `order_status`: `O` active, `T` activation time not reached.
`ord_type='1'` denotes a market order for source entry types `f`/`g`.
`liquidity_type='E'` is a quote; missing or `I` means execution only against
internal liquidity was allowed at registration.

`size` is documented in instrument units for source entry types `A`/`B` and in
lots otherwise. `total_volume` is monetary for auction market orders `f`/`g`,
while other order types contain lot quantity. Consumers need an entry-type
specific unit contract.

The description of `order_id` mentions the trade channel and `entry_type='z'`
inside an order-table section. Its identity, uniqueness scope and relationship
to `t_trade.ref_order_id` require observation.

`md_entry_date` and `trade_session_date` are documented as available from
2025-12-08. The latter uses the nearest normal session date for the additional
weekend session (ДСВД).

### `t_trade`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trade_id UInt64 [+]; aggressor_side Enum [+]; price Decimal64(6) [+]
entry_type String [+]; size Int64 [+]; trade_value Decimal64(6) [+]
ref_order_id UInt64; settl_date Date32; settl_type String
accrued_interest_amt Decimal64(6); yield Decimal64(6)
price_repo Decimal64(6); price_type Int32; repo_to_px Decimal64(6)
buy_back_px Decimal64(6); buy_back_date Date32; repo_term UInt32
total_volume Decimal64(6); trd_session_id String [+]; trd_session String
no_trd_session String; security_statistics FixedString(1)
seq_num UInt32 [+]; rpt_seq UInt32 [+]; md_entry_date Date32
trade_session_date Date32
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`entry_type='z'` denotes all/anonymous trades. `trade_id` is the exchange trade
number. `ref_order_id` points to the passive order and is unique only within
instrument and trading session. `aggressor_side` is reported as `BUY`/`SELL`,
but its supplied active/passive prose is ambiguous; verify before signing.

`settl_type` is tenor-like (`T1=TOM`, `T2=SP`, `F3M=3M`). Repo fields include
rate, price type, second-leg amount, buy-back amount/date and a calendar-day
term counted from the day after first-leg settlement through second-leg
settlement inclusive. `md_entry_date` and `trade_session_date` are documented
from 2025-12-08.

## Statistics and index

### `t_statistics`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
entry_id UInt64; entry_type String [+]; price Decimal64(7); size Decimal64(2)
trade_value Decimal64(6); total_num_of_trade Int32; quote_condition String
trade_condition String; net_chg_prev_day Decimal64(7)
chg_from_wa_price Decimal64(7); price_improvement Decimal64(7)
accrued_interest_amt Decimal64(6); settl_date Date32; settl_type String
settl_date2 Date32; offer_nb_or Int32; bid_nb_or Int32
bid_market_size Int64; ask_market_size Int64; yield Decimal64(6)
open_close_settl_flag String; min_curr_price Decimal64(7)
min_curr_price_chg_time String; cx_flag Boolean; volume_indicator UInt32
start_time String; trd_session_id String [+]; trd_session String
no_trd_session String; security_statistics FixedString(1)
md_update_action Enum [+]; seq_num UInt32 [+]; rpt_seq UInt32 [+]
pml_upper_limit Decimal64(6); pml_lower_limit Decimal64(6)
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Reported `entry_type` groups:

| Values | Meaning |
|---|---|
| `0`, `1`, `2` | bid, ask, last trade |
| `4`, `5`, `7`, `8`, `9` | open/first, prior-day close/last, high, low, weighted average |
| `A`, `B` | imbalance, trade volume |
| `N`, `O` | maximum bid, minimum ask |
| `Q`, `W`, `c` | closing-auction calculation, opening/closing-auction price and volume |
| `e`, `f`, `g` | unsecured-trading prohibition and buy/sell auction market order |
| `h`, `k`, `i`, `j` | pre/post-trading price and demand/supply |
| `l`, `m`, `p`, `q`, `r` | market price 2, market price, official current, recognized quote, official close |
| `v`, `w`, `s`, `x` | aggregate bid/offer and large-block auction price/volume |
| `y`, `u`, `z`, `G` | accrued interest, duration, all trades, order-price limits |

The source describes `q` partly using FX-fixing language despite this being the
stock section. Applicability of that phrase here is unresolved.

Value columns must be selected per `entry_type`: the table mixes prices,
amounts, trade counts, queue counts, yields, duration, accrued interest, flags
and auction indicators. `trade_condition`: `R` opening, `AJ` official closing,
`98` minimum, `99` maximum. `open_close_settl_flag`: `4` prior day, `5` NFA
price. `volume_indicator` ranges `0..3` for large-block order-volume state.

`pml_upper_limit`/`pml_lower_limit` are documented from 2025-12-08.

### `t_index`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
entry_type String [+]; price Decimal64(6) [+]; trade_value Decimal64(6)
trade_condition String; index_cross_rate Decimal64(6)
trd_session_id String [+]; security_statistics String
md_update_action Enum [+]; seq_num UInt32 [+]; rpt_seq UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`entry_type='3'` denotes index/fixing values. `trade_condition` values are `R`
opening, `AJ` official close, `98` minimum and `99` maximum.
`index_cross_rate` is the foreign-exchange rate used in index calculation.

Earlier bounded evidence verified `IMOEX` access through an installed wrapper
that fixes board `TQBR`. That does not prove all symbols, boards, physical DDL,
or equivalence to the derivatives index table.

## Status tables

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

Reported status values: `18` no trading/closed (duplicate labels), `118`
opening, `103` closing, `2` interruption, `17` normal, `102` closing auction,
`106` large-block auction, `107` discrete auction, `119` opening auction,
`120` trading at closing-auction price. The source says primary-placement
auction data represented by `auction_indicator` are not currently published.

### `t_trading_session_status`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; trd_session_id String [+]
trd_session_status Int32 [+]; text String; stream_type String [+]
seq_num UInt32 [+]; sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Status values: `100` connected, `101` lost, `102` restored without restart,
`103` restored after restart, `105/106` main start/end, `107/108` additional
start/end, `109` day end, `110` other, `111/112` morning start/end.
`stream_type`: `OLR` orders, `TRL` trades, `MSR` statistics, `ISF` instrument
definitions. Free-form `text` is payload and outside inventory scope.

## `t_security_definition`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
security_id String [+]; security_id_source String [+]; product Int32
complex_product Int64; evening_session FixedString(1)
morning_session FixedString(1); investor FixedString(1) [+]
asset FixedString(12); gc_pool_id FixedString(12); sub_ord_bond FixedString(1)
high_risk FixedString(1); coupon_start_date Date32; cfi_code String
security_type String; maturity_date Date32; settl_date Date32; settl_type String
orig_issue_amt UInt64; coupon_payment_date Date32; coupon_rate Decimal64(6)
settl_fixing_date Date32; dividend_net_px Decimal64(6); security_desc String
encoded_security_desc String; quote_text String; instr_attrib_type Int32
instr_attrib_value String; currency String; settl_currency String
round_lot Decimal64(6); lot_divider Int32; trd_session_id String
trd_session_sub_id String; security_trd_status Int32; order_note Int32
price_type int32; state_security_id String; encoded_short_security_desc String
market_code String; min_price_increment Decimal64(6); face_value Decimal64(6)
repo_to_price Decimal64(6); base_swap_px Decimal64(6)
buy_back_price Decimal64(6); buy_back_date Date32; shares_issued Decimal128(6)
seq_num UInt32 [+]; weekend_session String
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Material domains:

- `investor`: `Y` qualified investors only, `N` any investors, `U` qualified
  legal entities;
- `evening_session`, `morning_session`, `sub_ord_bond`, `high_risk` and
  `weekend_session`: reported `Y/N` flags; absent `high_risk` means `N`;
- `instr_attrib_type`: `8` coupon period, `27` number of price decimals;
- `price_type`: `1` percent of nominal, `2` per unit;
- `security_type` includes equity, bond, fund, receipt, basket, structured,
  clearing-certificate and other codes listed by the source;
- `round_lot` and `lot_divider` determine tradable quantity increments;
- `currency` is nominal currency and `settl_currency` settlement currency.

The lowercase reported type `int32` for `price_type` is preserved pending DDL.
`weekend_session` is documented from 2025-12-08. Reference rows' version grain,
effective dates and replacement behavior are unresolved.

## Order-book tables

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

Earlier evidence establishes use by installed `q.py`; intermediate physical
columns, coverage and snapshot/dedup semantics still require bounded checks.

### `t_order_book_flat_20`

Reported deduplicated 20-level book retained for 10 calendar days:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trd_session_id String [+]
bid_size_{1..20} Int64; bid_price_{1..20} Decimal64(6)
ask_price_{1..20} Decimal64(6); ask_size_{1..20} Int64
```

### `t_best_order_book`

Reported deduplicated level-1 book retained for 10 calendar days:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trd_session_id String [+]; bid_size Int64; bid_price Decimal64(6)
ask_price Decimal64(6); ask_size Int64
```

Both 10-day statements are reported policy, not observed TTL.

## Historical logs

### `t_full_order_log`

Reported SE/Bonds archives: `OrderLog<date>.7z`.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
order_id UInt64 [+]; price Decimal64(6) [+]; entry_type Enum [+]
size Int64 [+]; md_update_action UInt32 [+]; seq_num UInt32 [+]
trade_id UInt64; trade_price Decimal64(6)
```

`entry_type`: `BUY`/`SELL`. Numeric `md_update_action`: `0` cancellation, `1`
placement, `2` trade. `size` is placed visible volume for `1`, trade volume for
`2`, remaining visible volume for `0`; trade fields apply only to `2`.

The description calls `order_id` an exchange “deal number”, conflicting with
the column/source field `ORDERNO`. Verify identity and uniqueness. Timestamp
precision is reported as milliseconds before March 2016 and microseconds from
March 2016.

### `t_full_trade_log`

Reported SE/Bonds archives: `TradeLog<date>.7z`, data before 2019-01-01.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trade_id UInt64 [+]; price Decimal64(6) [+]; buy_order_no UInt64 [+]
size Int64 [+]; sell_order_no UInt64 [+]
```

The same March-2016 timestamp precision boundary is reported.

## Parameterized calculation objects

The source calls these “views” and invokes them with named arguments. Exact
object type and implementation remain unresolved.

Common parameters: `start_time DateTime64`, `end_time String`, `symbol String`,
`trd_session_id String`. Bucketed objects add `bucket_interval Int32` and
`units String`; TWAP/VWAP document second/minute/day, while book views also
document millisecond. The source simultaneously says the bucket must be `>0`
and permits `0` for the whole range.

`vw_twap` and `vw_vwap` return `time DateTime64`, `value Float64` and add
`isin String`. If `isin` is non-empty the source says calculation uses it;
symbol-based calculation requires an empty `isin`.

Representative call shape:

```sql
SELECT *
FROM moex_stock.vw_vwap(
  bucket_interval=1,
  units='minute',
  symbol='SBER',
  isin='',
  trd_session_id='TQBR',
  start_time='2024-01-12 06:49:00.000',
  end_time='2024-01-12 10:00:00.000'
)
```

### Order-book VWAP family

All outputs contain `time DateTime64`, `ask_value Float64`, `bid_value Float64`.

| Object | Additional parameters | Buckets |
|---|---|---|
| `vw_ob_vwap_volume` | `max_depth_shares Int32` | yes |
| `vw_ob_vwap_volume_run_aggr` | `max_depth_shares Int32` | no |
| `vw_ob_vwap_level` | `max_level Int32` | yes |
| `vw_ob_vwap_level_run_aggr` | `max_level Int32` | reportedly no |
| `vw_ob_vwap_volume_level` | `max_depth_shares Int32`, `max_level Int32` | yes |
| `vw_ob_vwap_volume_level_run_aggr` | both | no |

Naming conflict: the `vw_ob_vwap_volume_level` section is headed
`moex_fx.vw_ob_vwap_volume_level`, its internal schema label says
`moex_fx.vw_ob_vwap_volume`, and its example calls
`moex_stock.vw_ob_vwap_volume_level`. The stock name is only a candidate until
system-catalog verification.

Interface conflict: the documented parameter list for
`vw_ob_vwap_level_run_aggr` has no bucket fields, but its example passes
`bucket_interval` and `units`. Verify actual signature.

### Vertical order-book family

Base `vw_order_book_wide` output:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trd_session_id String [+]; level UInt16 [+]
bid_size Int64; bid_price Decimal64(6); ask_price Decimal64(6); ask_size Int64
```

`vw_order_book_wide_with_yield` adds `bid_yield Decimal64(6)` and
`ask_yield Decimal64(6)`. Both take start/end, symbol, board and `max_level`.

`vw_last_order_book_wide` and `vw_last_order_book_wide_with_yield` add
`time_interval DateTime64` to the corresponding output and add bucket interval
and units to return the last book within each interval.

Yield convention, bond clean/dirty price input, accrued-interest treatment and
calculation methodology are unresolved.

## Verification priorities

1. Resolve the cross-database name conflict for
   `vw_ob_vwap_volume_level` and the run-aggregate parameter signature.
2. Reconcile selected physical DDL with bounded `DESCRIBE TABLE` and
   `SHOW CREATE TABLE`; preserve earlier observed facts separately.
3. Establish timestamp precision/timezone and event/availability semantics;
   verify columns activated from 2025-12-08 and the March-2016 history boundary.
4. Verify enums, sequence reset scope, keys, correction/dedup behavior and
   aggressor-side semantics.
5. Observe actual 10-day TTL and bounded symbol/board/date coverage.
6. Define type-specific statistic units and bond yield conventions before use.
7. Verify parameterized objects on one symbol/board and a short interval.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
