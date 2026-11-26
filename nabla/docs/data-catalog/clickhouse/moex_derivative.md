# ClickHouse database `moex_derivative`

Status: mixed evidence. Previously qualified facts for `t_index` remain
bounded [operator evidence for seven index series](../datasets/market-context.md). Everything transcribed below from
the 2026-07-01 internal documentation page is **reported**.

## Evidence boundary and notation

The user supplied the documentation on 2026-09-07. No new ClickHouse query was
run. Author/editor identities were intentionally omitted. Cluster placement,
physical DDL, access, current population and freshness are not established by
this page.

`[+]` reproduces the source marker. A missing marker is not interpreted as
nullable. Most types are reproduced exactly; unparameterized `DateTime64`,
`Enum` and `Decimal64` require `DESCRIBE TABLE` to establish precision,
timezone or enum mapping.

The source describes the derivatives section as covering futures, options and
related contracts across equity, commodity and money subsections.

## Shared domains and lifecycle fields

Live-feed tables repeatedly document:

- `type`: `F` = futures, calendar spreads and collateral futures for equity
  options; `O` = options; `S` = equities, bonds or commodities;
- `security_id_source=8`: Exchange Symbol;
- `md_update_action`: `ADD`, `UPDATE`, `DELETE`;
- `seq_num`: message sequence number;
- `rpt_seq`: last incremental update included in the current instrument
  snapshot;
- `time`: MOEX transaction-recording timestamp, unless a table says otherwise.

Common processing timestamps are:

| Column | Reported meaning |
|---|---|
| `sending_time DateTime64` | exchange packet send time |
| `capture_time DateTime64` | collector packet capture time |
| `collector_decode_time DateTime64` | packet sent to decoder |
| `collector_queue_time DateTime64` | packet placed in queue |
| `collector_sending_time DateTime64` | collector sends data for persistence |
| `reader_capture_time DateTime64` | loader captures data |
| `reader_write_db_time DateTime64` | loader sends data to database |
| `write_time DateTime64` | database write time, only where documented |

Timezone and precision are absent from the supplied definitions.

## Object index

| Object | Reported purpose / retention |
|---|---|
| `t_order` | live order updates; source tags `40002=ORDERS-LOG`, `35=X/W` |
| `t_trade` | live trades |
| `t_statistics` | session statistics and market measures |
| `t_index` | indices, FX rates and fixings |
| `t_security_definition` | instrument reference/static data |
| `t_volatility` | option volatility and theoretical prices |
| `t_security_status` | instrument status changes |
| `t_discrete_auction` | derivatives opening-auction events |
| `t_trading_session_status` | session and interim-clearing events |
| `t_news` | SPECTRA administrator / SKRIN messages |
| `t_order_book_flat` | horizontal 50-level order book |
| `t_order_book_flat_20` | deduplicated 20-level book; reported 10 calendar days |
| `t_best_order_book` | deduplicated level-1 book; reported 10 calendar days |
| `t_security_group_status` | group trading-status changes |
| `t_full_order_log` | historical full order log |
| `t_full_trade_log` | historical full trade log |
| `t_trade_of_the_book` | historical trades with open interest |
| `t_top_of_the_book` | historical trades and best orders |
| `vw_twap`, `vw_vwap` | parameterized TWAP/VWAP calculations |
| `vw_ob_vwap_*` | parameterized depth/level order-book VWAP calculations |
| `vw_order_book_wide`, `vw_last_order_book_wide` | vertical order-book projections |

## Live order, trade and statistics streams

### `t_order`

Reported columns:

```text
ulid FixedString(26) [+]
time DateTime64 [+]
type FixedString(1) [+]
symbol String [+]
security_id UInt64 [+]
security_id_source UInt32 [+]
entry_type String [+]
order_id UInt64 [+]
price Decimal64(6) [+]
size Int64
last_px Decimal64(6)
last_qty Int64
trade_id UInt64
exchange_trd_session_id UInt32 [+]
md_flags Int32 [+]
md_flags2 Int32 [+]
md_update_action Enum [+]
seq_num UInt32 [+]
rpt_seq UInt32 [+]
sending_time DateTime64 [+]
capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]
collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]
reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

`entry_type` is reported as `BUY` or `SELL`. `last_px`, `last_qty` and
`trade_id` carry execution data when applicable. `md_flags` is a bit mask with
documented meanings including quote/counter-order/off-book, last in
transaction, passive-cross removal, fill-or-kill, move/delete/group-delete,
addressed/link order, cross-trade residual removal, Cancel On Disconnect, RFS,
book-or-cancel and discrete-auction flags.

Conflict: the source declares `md_flags Int32`, but documents values up to
`0x4000000000000000`, which cannot fit in 32 bits. Physical type and decoding
are unresolved.

### `t_trade`

Reported columns:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1)
symbol String [+]; security_id UInt64; security_id_source UInt32 [+]
entry_type String [+]; trade_id UInt64 [+]; price Decimal64(6) [+]
size Int64 [+]; md_entry_trd_type String; md_price_level UInt32
exchange_trd_session_id UInt32 [+]; trd_session FixedString(1)
currency String; market_depth UInt32; number_of_orders Int32
aggressor_side Enum; trd_type Int32; last_px Decimal64(6); md_flags Int32
open_interest Int64; md_entry_synthetic_size Int64
seq_num UInt32 [+]; rpt_seq UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`entry_type='2'` means Trade. `aggressor_side` is `SELL` or `BUY` as supplied;
the prose describing passive/aggressive pairing is ambiguous and requires a
trade-sign check. `trd_session`: `S` opening auction, `N` normal trading.
Reported `trd_type` values: `0` market, `22` addressed, `45` option exercise,
`1000` futures execution, `1003` option expiry, `2002` RFS, `1004` exit from an
auto-rolled one-day future. `md_flags`: `0x1` main-clearing fixing, `0x100`
fixing. The source does not list `write_time` for this table.

### `t_statistics`

Reported columns:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1) [+]
symbol String [+]; security_id UInt64 [+]; security_id_source UInt32 [+]
entry_type String [+]; entry_id UInt64; price Decimal64(6); size Int64
md_entry_trd_type String; md_price_level UInt32
exchange_trd_session_id UInt32 [+]; trd_session FixedString(1)
currency String; market_depth UInt32; number_of_orders Int32; trd_type Int32
last_px Decimal64(6); md_flags Int32; open_interest Int64
md_entry_synthetic_size Int64; md_update_action Enum [+]
seq_num UInt32 [+]; rpt_seq UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Reported `entry_type` domain:

| Value | Meaning |
|---|---|
| `4`, `5`, `6` | opening, closing, settlement price |
| `7`, `8`, `9` | session high, low, VWAP |
| `B`, `C` | cumulative trade volume, open interest |
| `v`, `w` | bid/offer volume including synthetic liquidity |
| `x`, `y` | bid/offer volume excluding synthetic liquidity |
| `s`, `u`, `W`, `z` | market capitalization, swap rate, opening-auction price, dividend adjustment for perpetual index futures |

Other optional-field semantics mirror the reported trade feed. The source does
not list `write_time`.

## Index stream

### `t_index`

Reported columns:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
security_id_source UInt32 [+]; entry_type String [+]; price Decimal64(6)
index_cross_rate Decimal64(6); md_update_action Enum [+]
seq_num UInt32 [+]; rpt_seq UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Reported `entry_type`: `3` index value, `4` opening price, `5` closing price,
`7` high, `8` low, `B` cumulative volume, `s` market capitalization.
`index_cross_rate` is used for `entry_type='3'` in the INDEX stream.

Material unresolved conflict with existing evidence:

- the current AI Alpha contract selects `entry_type='4'`, while this page calls
  it opening price; do not rename or reinterpret the production selection
  without reconciliation against raw rows and MOEX semantics;
- documentation says `price Decimal64(6)`, while the bounded operator result
  decoded it as `Nullable(Decimal(38,6))`;
- earlier evidence observed partition `toYYYYMM(time)` and key `(time,symbol)`;
  this documentation does not state physical DDL.

## Instrument reference and state

### `t_security_definition`

Reported source tags: `40002=OPT_INFO_SSF/FUT_INFO_SSF/SPOT_INFO_SSF`,
`35=d/f/BP`.

Reported columns, in source order:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1) [+]
symbol String [+]; security_desc String; security_id UInt64 [+]
security_id_source UInt32 [+]; security_alt_id String
security_alt_id_source String; cfi_code String; security_type String
strike_price Decimal64(6); contact_miltiplier Decimal64(2)
security_trd_status UInt32; currency String; market_id String
market_segment_id String; trd_session_id UInt32
exchange_trd_session_id UInt32; volatility Decimal64(6); md_feed_type String
market_depth UInt32; md_book_type UInt32; underlying_symbol String
underlying_board String; underlying_security_id String
underlying_future_id UInt64; low_limit_px Decimal64(6)
high_limit_px Decimal64(6); min_price_increment Decimal64(6)
min_price_increment_amount Decimal64(6); initial_margin_on_buy Decimal64(6)
initial_margin_on_sell Decimal64(6); initial_margin_syntetic Decimal64(6)
quotation_list String; theor_price Decimal64(6); theor_price_limit Decimal64(6)
leg_symbol String; leg_security_id String; leg_ratio_qty Decimal64(6)
instr_attrib_type Int32; instr_attrib_value String; underlying_qty Decimal64(6)
underlying_currency String; event_type Int32; event_date Date32
event_time DateTime64; maturity_date Date32; maturity_time String; flags UInt64
min_price_increment_amount_curr Decimal64(6); settl_price_open Decimal64(6)
valuation_method String; risk_free_rate Decimal64(6)
fixed_spot_discount Decimal64(6); projected_spot_discount Decimal64(6)
settl_currency String; negative_prices UInt32
derivative_contract_multiplier Int32; interest_rate_risk_up Decimal64(6)
interest_rate_risk_down Decimal64(6); risk_free_rate_two Decimal64(6)
interest_rate_two_risk_up Decimal64(6)
interest_rate_two_risk_down Decimal64(6); seq_num UInt32 [+]
trade_mode_id Int32; group_mask Int64; section_id Int32
base_contract_id Int32; trade_period_access UInt64
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Important domains:

- `security_alt_id_source`: `8` Exchange Symbol, `4` ISIN;
- `security_type='MLEG'`: calendar spread;
- `market_id='MOEX'`; `market_segment_id='D'` derivatives, `S*` securities,
  bonds or commodities;
- `trd_session_id`: `1` day, `3` morning, `5` evening;
- `md_book_type`: `1` top of book, `2` price depth;
- `valuation_method`: `FUT` futures-style, `EQTY` premium/equity-style;
- `negative_prices`: `0` positive-only, `1` not restricted to positive;
- `section_id`: `0` all, `1` equity, `2` commodity, `3` money;
- `trade_period_access` mask: `0x1` main, `0x2` evening, `0x4` weekend
  additional, `0x8` morning.
- `trade_mode_id`: `1` anonymous futures, `3` anonymous options, `14`
  anonymous calendar spreads, `17` addressed collateral instruments, `18`
  anonymous auto-rolled one-day futures;
- `group_mask`: `0x1` free, `0x2` halt-mask overflow, `0x4` additional-session
  trading prohibited, `0x10` delivery in interim clearing, `0x20`
  discrete-auction halts.

The documented `flags UInt64` mask includes additional-session, anonymous,
non-anonymous, main-session, spread, collateral and execution-clearing flags;
for options it documents the first four of these. Exact bit behavior should be
validated against the feed specification before filtering.

`security_trd_status` and status masks are described again under status tables.
`event_type` values `7` and `101` relate to end-of-circulation/expiry dates and
times, but the source layout does not unambiguously map each code.

Apparent source spellings `contact_miltiplier` and
`initial_margin_syntetic` are preserved. Verify whether these are physical
column names or documentation typos.

### `t_volatility`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
security_id UInt64 [+]; security_id_source UInt32 [+]
volatility Decimal64(6); theor_price Decimal64(6)
theor_price_limit Decimal64(6); seq_num UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

### `t_security_status`

Reported source tags: `40002=OPT_INFO_SSF/FUT_INFO_SSF/SPOT_INFO_SSF`, `35=f`.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1) [+]
symbol String [+]; security_id UInt64 [+]; security_id_source UInt32 [+]
security_trd_status UInt32; low_limit_px Decimal64(6)
high_limit_px Decimal64(6); initial_margin_on_buy Decimal64(6)
initial_margin_on_sell Decimal64(6); initial_margin_syntetic Decimal64(6)
seq_num UInt32 [+]; sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Reported `security_trd_status`: `21` assigned/removal-only, `17` open,
`2` market-wide halt/removal-only, `18` completed, `119` opening auction,
`121` opening auction completed, `122` instrument session suspended/removal-only,
`20` unknown.

### `t_security_group_status`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1) [+]
security_group_id UInt64; halt_type UInt32 [+]; trade_mode_mask UInt32
roup_mask UInt64; section_id UInt32; base_contract_id Int32
security_trd_status UInt32; seq_num UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]; write_time DateTime64 [+]
```

Here `time` is specifically described as FAST `TransactTime` encoded in UTC.
`halt_type`: `0` clear all group statuses; `1` session; `2` section; `3`
section+mode; `4` base futures contract; `5` mode instruments; `6` mode+base
contract; `7` group; `8` group+base contract. Group status values include `18`
not tradable, `2` halt except cancellation, `123` close-position-only, `119`
opening auction and `17` ready.

`trade_mode_mask` reports one-bit selectors: `0` all, `0x1` futures, `0x4`
options, `0x2000` calendar spreads, `0x10000` collateral, `0x20000` auto-rolled
one-day futures. The reported group-mask domain matches the reference table's
`group_mask` meanings.

The reported name `roup_mask` is likely missing its initial `g`, but is retained
until physical verification.

## Auctions, sessions and news

### `t_discrete_auction`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1) [+]
trd_ses_close_time_from DateTime64 [+]
trd_ses_close_time_till DateTime64 [+]; trd_ses_open_time DateTime64 [+]
auction_id UInt64 [+]; exchange_trd_session_id UInt32 [+]
event_id_open Int32 [+]; event_id_close Int32 [+]; underlying_symbol String
seq_num UInt32 [+]; trade_period_id Int64
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

The three session timestamps describe the opening-auction order-acceptance
window and its close interval.

### `t_trading_session_status`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1) [+]
trd_session_open_time DateTime64 [+]; trd_session_close_time DateTime64 [+]
trd_session_interm_clearing_start_time String [+]
trd_session_interm_clearing_end_time String [+]; trd_session_id UInt16 [+]
exchange_trd_session_id UInt32 [+]; trd_session_status UInt16 [+]
market_Id String [+]; market_segment_id String [+]
trd_session_event UInt16 [+]; stream_type LowCardinality(String) [+]
seq_num UInt32 [+]; trade_period_id Int64
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`trd_session_id`: `1` day, `3` morning, `5` evening.
`trd_session_status`: `4` assigned, `2` open, `1` suspended, `3` completed.
`trd_session_event`: `0` resume after clearing/night break, `1` open/close,
`3` status change. Source capitalization `market_Id` is retained pending DDL.

### `t_news`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; news_id String [+]
language_code String; urgency UInt32; head_line String [+]; text String [+]
market_id String [+]; market_segment_id String [+]; seq_num UInt32 [+]
sending_time DateTime64 [+]; capture_time DateTime64 [+]
collector_decode_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

`text` is UTF-8 from FAST gate; reported segments include `F` futures and
`SKRIN`. News text itself is proprietary payload and is outside inventory scope.

## Order-book snapshots

### `t_order_book_flat`

Horizontal 50-level snapshot:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1)
symbol String [+]
bid_size_{1..50} Int64; bid_price_{1..50} Decimal64(6)
ask_price_{1..50} Decimal64(6); ask_size_{1..50} Int64
collector_calculation_time DateTime64 [+]; collector_queue_time DateTime64 [+]
collector_sending_time DateTime64 [+]; reader_capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]
```

Intermediate levels are represented by the source ellipsis; physical column
expansion and ordering require `DESCRIBE TABLE`.

### `t_order_book_flat_20`

Reported as a deduplicated horizontal 20-level snapshot retained for 10
calendar days:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1)
symbol String [+]
bid_size_{1..20} Int64; bid_price_{1..20} Decimal64(6)
ask_price_{1..20} Decimal64(6); ask_size_{1..20} Int64
```

The retention statement is reported policy, not observed TTL.

### `t_best_order_book`

Reported as a deduplicated level-1 book retained for 10 calendar days:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; type FixedString(1) [+]
symbol String [+]; bid_size Int64; bid_price Decimal64(6)
ask_price Decimal64(6); ask_size Int64
```

## Historical full logs

Historical objects use a different `type` domain: `F` futures, `C` call options,
`P` put options. Do not join it directly to the live-feed `F/O/S` domain.

### `t_full_order_log`

Reported source archives: type A, `fut_log.7z` and `opt_log.7z`.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
type String [+]; order_id UInt64 [+]; action UInt32 [+]
price Decimal64(6) [+]; size Int64 [+]; order_side Enum [+]
trade_id UInt64; trade_price Decimal64(6)
```

`action`: `0` cancelled, `1` added, `2` filled by trade. `trade_id` and
`trade_price` are populated only for `action=2`. The source description calls
`order_id` a deal number, which conflicts with the field name.

### `t_full_trade_log`

Reported archives: `fut_deal.7z`, `opt_deal.7z`.

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
type String [+]; trade_id UInt64 [+]; price Decimal64(6) [+]
size Int64 [+]; open_interest Int64 [+]; order_side Enum [+]
```

### `t_trade_of_the_book`

Reported as type B, using `fut_deal.7z`, `opt_deal.7z`; schema is identical to
the documented `t_full_trade_log` signature above.

### `t_top_of_the_book`

Reported as type B, using `fut_tick.7z`, `opt_tick.7z`:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
type String [+]; order_side Enum [+]; trade_id UInt64
price Decimal64(6) [+]; size Int64 [+]
```

For all historical logs, `order_side` is reported as `BUY`/`SELL`; the source
calls it trade direction but also describes the side of the order closed by the
trade. Aggressor/passive semantics require verification.

## Parameterized calculation objects

The source calls these objects “views” and invokes them with arguments after
the object name. Exact ClickHouse object type and implementation must be checked
with `SHOW CREATE TABLE` or the relevant system catalog.

### Common parameters

| Parameter | Reported type | Meaning |
|---|---|---|
| `start_time` | `DateTime64` | interval start |
| `end_time` | `String` | interval end, despite datetime-like examples |
| `bucket_interval` | `Int32` | interval magnitude; source inconsistently says `>0` and also allows `0` for whole range |
| `units` | `String` | `second`, `minute`, `day`; empty for whole-range mode |
| `symbol` | `String` | MOEX security code |

### TWAP and trade VWAP

| Object | Output | Parameters |
|---|---|---|
| `vw_twap` | `time DateTime64`, `value Float64` | common bucketed parameters |
| `vw_vwap` | `time DateTime64`, `value Float64` | common bucketed parameters |

Reported call shape:

```sql
SELECT *
FROM moex_derivative.vw_twap(
  bucket_interval=60,
  units='second',
  symbol='GOLD-3.24',
  start_time='2024-02-14 10:00:00.000',
  end_time='2024-02-14 11:00:01.000'
)
```

`vw_vwap` uses the same argument shape.

### Order-book VWAP family

| Object | Reported output | Additional parameters | Buckets |
|---|---|---|---|
| `vw_ob_vwap_volume` | `time`, `ask_value Float64`, `bid_value Float64` | `max_depth_shares Int32` | yes |
| `vw_ob_vwap_volume_run_aggr` | same | `max_depth_shares Int32` | no |
| `vw_ob_vwap_level` | same | `max_level Int32` | yes |
| `vw_ob_vwap_level_run_aggr` | same | `max_level Int32` | no |
| `vw_ob_vwap_volume_level` | same | `max_depth_shares Int32`, `max_level Int32` | yes |
| `vw_ob_vwap_volume_level_run_aggr` | same | `max_depth_shares Int32`, `max_level Int32` | no |
| `vw_two_ob_vwap_volume_run_aggr` | `time`, two ask/bid pairs as scale-unspecified `Decimal64` | `max_depth_shares`, `max_depth_shares2` | no |
| `vw_three_ob_vwap_volume_run_aggr` | `time`, three ask/bid pairs as scale-unspecified `Decimal64` | `max_depth_shares`, `max_depth_shares2`, `max_depth_shares3` | no |

The heading for `vw_ob_vwap_volume_level` is followed in the source by the
conflicting name `moex_derivative.vw_ob_vwap_volume`, while its example uses
`vw_ob_vwap_volume_level`. The latter is used as the catalog identifier but the
conflict remains unresolved.

The two- and three-depth examples pass an undocumented `max_level=5`; verify
whether it is accepted. Their `Decimal64` output types omit scale.

### Vertical order-book views

`vw_order_book_wide` output:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; symbol String [+]
trd_session_id String [+]; level UInt16 [+]
bid_size Int64; bid_price Decimal64(6); ask_price Decimal64(6); ask_size Int64
```

Parameters: `start_time DateTime64`, `end_time String`, `symbol String`,
`trd_session_id String`, `max_level Int32`.

`vw_last_order_book_wide` adds `time_interval DateTime64 [+]` to the same
output and adds `bucket_interval Int32`, `units String` to the parameters. It
returns the last vertical book for each interval.

## Verification priorities

1. Resolve the `t_index.entry_type='4'` semantic and `price` type conflict
   before changing any AI Alpha consumer.
2. Run bounded `DESCRIBE TABLE`/`SHOW CREATE TABLE` for selected high-value
   objects to resolve physical types, enums, markers, keys and apparent typos.
3. Verify timezone/precision for every `DateTime64` lifecycle stage and define
   event-time versus availability-time contracts.
4. Observe actual TTL for the reported 10-day deduplicated books.
5. Establish order/trade grain, replay rules, `seq_num`/`rpt_seq` reset scope,
   corrections, duplicates and aggressor-side semantics.
6. Verify parameterized calculation behavior on one symbol and bounded time
   range without broad `SELECT *` exports.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
