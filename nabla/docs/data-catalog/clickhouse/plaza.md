# ClickHouse database `plaza`

Status: all schemas on this page are **reported** from internal documentation;
none has been observed from ClickHouse.

## Evidence boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-03-13. No database query was run. Author identity is intentionally
omitted. Cluster placement, physical DDL, access, population and freshness are
unresolved.

The source describes Plaza II as the gateway protocol/software between the
SPECTRA derivatives trading/clearing system and certified broker systems. This
is context, not proof of coverage or entitlement for a specific table.

`[+]` reproduces the source marker; absence is not treated as physical
nullability. Types and names that look malformed are retained verbatim and
called out explicitly.

## Replication lifecycle

Many tables report these fields:

| Column | Reported meaning |
|---|---|
| `repl_id Int64` | unique record identifier for replication, even if business keys exist |
| `repl_rev Int64` | globally increasing table revision assigned on insert/update/delete |
| `repl_act Int64` | deletion marker: zero active, nonzero deleted |

It is **inferred** that a current-state query may need the maximum `repl_rev`
per `repl_id`, followed by exclusion of nonzero `repl_act`. This rule is not
approved until `SHOW CREATE TABLE`, engine/version behavior and bounded version
examples establish whether ClickHouse already collapses revisions, retains
tombstones, or uses another business-key model.

Common ingestion fields are `kafka_time` (GMSB Kafka write), `capture_time`
(collector capture), `reader_write_db_time` (sent for persistence) and
`write_time` (ClickHouse write). Their precision/timezone is unspecified.

## Object index

| Object | Reported purpose |
|---|---|
| `t_fut_sess_contents` | futures instruments by session |
| `t_opt_sess_contents` | options instruments by session |
| `t_opt_vcb`, `t_fut_vcb` | option/futures underlying-asset directories |
| `t_sess_option_series` | option series by session and risk/model parameters |
| `t_risk_info_black`, `t_risk_info_bach` | Black-Scholes and Bachelier curve parameters |
| `t_common` | session instrument state and market statistics |
| `t_deal` | anonymous trades |
| `t_volat` | option volatility/theoretical price |
| `t_volat_limit` | option premium limits |

## Session instrument directories

### `t_fut_sess_contents`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; isin_id Int32 [+]
short_isin String [+]; isin String; name String [+]; base_contract_code String [+]
sess_id Int32; date_exp_start Date32 [+]; date_exp_end Date32 [+]
last_trade_date Date32 [+]; inst_term Int32; limit_up Decimal64(6)
limit_down Decimal64(6); settlement_price_open Decimal64(6)
buy_deposit Decimal64(6); sell_deposit Decimal64(6); roundto Int32
min_step Decimal64(6); lot_volume Int32; step_price Decimal64(6)
is_trade_evening Int8; is_spread Boolean [+]; percent_rate Decimal64(6)
settlement_price Decimal64(6); signs Int32; ticker Int32; state Int32
multileg_type Int32; legs_qty Int32; step_price_clr Decimal64(6)
step_price_interclr Decimal64(6); step_price_curr Decimal64(6)
pct_yield_coeff Decimal64(6); pct_yield_total Decimal64(6)
enforce_ims_half_netting Boolean [+]; tas_base_fut_isin_id Int32
trade_period_access Int64; repl_id Int64 [+]; repl_rev Int64 [+]
repl_act Int64 [+]; settlement_price_clr Decimal64(6)
kafka_time DateTime64 [+]; capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]; write_time DateTime64 [+]
```

Important domains:

- `is_trade_evening`: `0` not traded, `1` additional session, `2` main session;
- `is_spread`: membership in an intermonth spread;
- `multileg_type`: `0` ordinary instrument, `3` calendar spread;
- `state`: `0` assigned/removal-only, `1` active, `2` market-wide halt,
  `3` forced end, `4` timed end, `5` instrument halt, `6` opening-auction
  start, `7` opening-auction end, `8` active/closing orders allowed, `9`
  opening auction/closing orders allowed;
- `signs` includes additional/main-session legacy flags, anonymous/
  non-anonymous, spread, futures, auto-rolled one-day futures, collateral,
  clearing-execution and unavailable TAS flags.

`settlement_price_clr` is annotated as loaded from 2026-03-23, ten days after
the page edit date. Presence/population at the documented snapshot is not
established.

### `t_opt_sess_contents`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; isin_id Int32 [+]
short_isin String [+]; isin String; name String [+]; base_contract_code String [+]
fut_isin_id Int32; sess_id Int32; settlement_price_open Decimal64(6)
base_im_covered_sell Decimal64(6); base_im_sell Decimal64(6); put Boolean [+]
strike Decimal64(6); roundto Int32; last_trade_date Date32 [+]; signs Int32
settlement_price Decimal64(6); base_im_buy Decimal64(6)
option_series_id Int32; state Int32; trade_period_access Int64
repl_id Int64 [+]; repl_rev Int64 [+]; repl_act lnt64 [+]
settlement_price_clr Decimal64(6); kafka_time DateTime64 [+]
capture_time DateTime64 [+]; reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

`put=0` means call and `put=1` put. `state` matches the futures state domain.
`signs` documents additional/main-session legacy plus anonymous and
non-anonymous flags. The reported type `lnt64` for `repl_act` is retained as an
apparent lowercase-L typo; likely `Int64`, but physical verification is
required. `settlement_price_clr` is annotated from 2026-03-23.

## Underlying-asset directories

### `t_opt_vcb`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; base_contract_id Int32 [+]
base_contract_code String [+]; rate_id Iint32; name String; exec_type String
curr String; trade_scheme String; negative_prices Boolean [+]
option_model Boolean [+]; settlement_currency String
repl_id Int64 [+]; repl_rev Int64 [+]; repl_act Int64 [+]
kafka_time DateTime64 [+]; capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]; write_time DateTime64 [+]
```

`exec_type`: `I` cash-settled, `T` equity delivery through ASTS, `D` other
delivery/currently unused. `trade_scheme`: `F` fully collateralized, `G`
collateral. `negative_prices`: `0` positive-limited, `1` negative allowed.
`option_model`: `0` Black-Scholes, `1` Bachelier, although the source labels it
“underlying type”. Reported `Iint32` for `rate_id` is an apparent typo.

### `t_fut_vcb`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; base_contract_id Int32 [+]
base_contract_code String [+]; rate_id Int32; name String; seccode String
exec_type String; curr String; trade_scheme String; section String; signs Int32
negative_prices Boolean [+]; option_model Boolean [+]; asset_class Int32
board_md String; repl_id Int64 [+]; repl_rev Int64 [+]; repl_act Int64 [+]
expiration_time DateTime64; kafka_time DateTime64 [+]; capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]; write_time DateTime64 [+]
```

Shared execution/trade/model domains match `t_opt_vcb`. `asset_class`: `1`
equity, `2` currency, `3` bond, `4` index, `5` commodity, `6` interest rate.
`signs` includes clearing timing, foreign-instrument, unavailable TAS and
qualified-investor flags. `expiration_time` is annotated from 2026-03-23.

## Option series and risk curves

### `t_sess_option_series`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; series_id Int32 [+]
underlying_id Int32 [+]; base_contract_id Int32 [+]; small_name String [+]
expiration_date Date32; expiration_anchor_date Date32; days_to_expiration Int32
years_to_expiration Decimal64(6); series_type String; strike_step Decimal64(6)
use_null_volat Boolean [+]; sub_risk Boolean [+]; volat_min Decimal64(6)
volat_max Decimal64(6); volatility_risk Decimal64(6)
volatility_mismatch_risk Decimal64(6)
a_black Decimal64(6); b_black Decimal64(6); c_black Decimal64(6)
d_black Decimal64(6); e_black Decimal64(6); s_black Decimal64(6)
a_bach Decimal64(6); b_bach Decimal64(6); c_bach Decimal64(6)
d_bach Decimal64(6); e_bach Decimal64(6); s_bach Decimal64(6)
m_bach Decimal64(6); r Decimal64(6); fixed_spot_discount Decimal64(6)
projected_spot_discount Decimal64(6); margin_style Int32
settlement_type Int32; exercise_style Int32; min_step Decimal64(6)
step_price Decimal64(6); lot_coefficient Int32
interest_rate_risk_up Decimal64(6); interest_rate_risk_down Decimal64(6)
step_price_curr Decimal64(6); underlying_price Decimal64(6); lot_volume Int32
sess_id Int32; step_price_clr Decimal64(6); step_price_interclr Decimal64(6)
r2 Decimal64(6); interest_rate2_risk_up Decimal64(6)
interest_rate2_risk_down Decimal64(6); repl_id Int64 [+]; repl_rev Int64 [+]
repl_act Int64 [+]; expiration_time DateTime64; kafka_time DateTime64 [+]
capture_time DateTime64 [+]; reader_write_db_time DateTime64 [+]
write_time DateTime64 [+]
```

Domains: `series_type` W/M/Q; `margin_style` `0` margin-style, `1` premium;
`settlement_type` `0` cash, `1` delivery; `exercise_style` `0` American, `1`
European. `years_to_expiration` is documented as calendar days divided by days
in year, while `days_to_expiration` uses working days on the local calendar.

`r` is risk-free rate. `r2` is FX2 risk-free rate for premium FX options or
dividend yield for premium index options. Model coefficients and risk rates
need scale/sign/methodology qualification. `expiration_time` is annotated from
2026-03-23.

### `t_risk_info_black`

```text
ulid FixedString(26) [+]; time DateTime64 [+]; option_series_id Int32 [+]
a Decimal64(6); b Decimal64(6); c Decimal64(6); d Decimal64(6)
e Decimal64(6); s Decimal64(6)
repl_id Int64 [+]; repl_rev Int64 [+]; repl_act Int64 [+]
kafka_time DateTime64 [+]; capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]; write_time DateTime64 [+]
```

### `t_risk_info_bach`

Same signature, with additional `m Decimal64(6)`. The source identifies these
as Black-Scholes and Bachelier volatility-curve parameters respectively.
Coefficient formula, interpolation/extrapolation, scale and effective session
are unresolved.

## `t_common`

Despite its reported purpose “general static session information”, the schema
contains dynamic market state:

```text
ulid FixedString(26) [+]; time DateTime64 [+]; isin_id Int32 [+]; sess_id Int32
best_buy Decimal64(6); xamount_buy Int64; orders_buy_qty Int64
xorders_buy_amount Int64; best_sell Decimal64(6); xamount_sell Int64
orders_sell_qty Int64; xorders_sell_amount Int64; open_price Decimal64(6)
close_price Decimal64(6); opening_auction_price Decimal64(6); price Decimal64(6)
trend Decimal64(6); xamount Int64; deal_time_ns DateTime64(6)
min_price Decimal64(6); max_price Decimal64(6); avr_price Decimal64(6)
xcontr_count Int64; capital Decimal128(6); total_premium_volume Decimal128(6)
deal_count Int64; settlement_price_open Decimal64(6); xpos Int64
mod_time_ns DateTime64(6); market_price Decimal64(6)
price_assigned_by_admin Int64; local_time DateTime64(6)
best_buy_native Decimal64(6); xamount_buy_native Int64
xorders_buy_amount_native Int64; best_sell_native Decimal64(6)
xamount_sell_native Int64; xorders_sell_amount_native Int64
swap_rate Decimal64(6); index_div Decimal64(6)
repl_id Int64 [+]; repl_rev Int64 [+]; repl_act Int64 [+]
kafka_time DateTime64 [+]; capture_time DateTime64 [+]
reader_write_db_time DateTime64 [+]; write_time DateTime64 [+]
```

Best prices and amounts have synthetic-inclusive and `_native`
synthetic-exclusive variants. `capital` excludes addressed trades, while
`xcontr_count` includes all addressed and anonymous trades. `swap_rate` and
`index_div` apply to perpetual futures.

`deal_time_ns` and `mod_time_ns` are typed `DateTime64(6)` but described as UNIX
nanoseconds in UTC. Scale six ordinarily represents microseconds, so type,
encoding and conversion must be observed before use. `local_time` is a
replication-monitoring field, not an event timestamp.

## Trades and option analytics

### `t_deal`

```text
ulid FixedString(26) [+]; time DateTime64(6) [+]; isin String [+]
id_deal Int64 [+]; xpos Int32 [+]; xamount Int64 [+]; price Decimal64(6) [+]
public_order_id Enum('BUY'=0, 'SELL'=1) [+]
kafka_time DateTime64(6) [+]; write_time DateTime64(6) [+]
```

The object contains anonymous trades. The name `public_order_id` conflicts with
its BUY/SELL enum values and generic “order identifier” description; do not
treat it as an ID or aggressor side until feed semantics are confirmed.

### `t_volat`

```text
ulid FixedString(26) [+]; time DateTime64(6) [+]; symbol String [+]
volat Decimal64(6); theor_price Decimal64(6); theor_price_limit Decimal64(6)
option_model Int32; write_time DateTime64(6) [+]
```

### `t_volat_limit`

```text
ulid FixedString(26) [+]; time DateTime64(6) [+]; symbol String [+]
board_id String; up_prem Decimal64(6); down_prem Decimal64(6)
write_time DateTime64(6) [+]
```

For both tables, option-model domain, volatility scale, theoretical-pricing
method, board/symbol uniqueness and update/availability semantics are
unresolved. The source contains a stray quote in the `theor_price_limit`
description; it is treated as documentation noise, not data syntax.

## Verification priorities

1. Establish physical replication engine/version behavior and an approved
   current-state/tombstone query before consuming replicated directories.
2. Resolve `Iint32`, `lnt64`, `public_order_id` semantics and nanosecond versus
   `DateTime64(6)` conflicts with bounded DDL and metadata.
3. Confirm fields annotated from 2026-03-23 and their actual first-populated
   timestamps.
4. Establish all timestamp precision/timezones and distinguish received,
   exchange/deal, Kafka, capture, monitoring and write time.
5. Reconcile natural business keys (`isin_id`, session, series, base contract)
   with replication identifiers and revisions.
6. Qualify Black-Scholes/Bachelier coefficient formulae, rate/volatility scale,
   calendars, settlement and exercise conventions with the data owner.
7. Observe bounded instrument/session/date coverage, duplicates, deletions and
   ingestion cadence without broad payload export.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
