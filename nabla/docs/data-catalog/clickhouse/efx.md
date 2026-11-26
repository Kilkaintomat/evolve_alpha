# ClickHouse database `efx`

Status: all contracts on this page are **reported** from internal
documentation; none has been observed from ClickHouse. Inventory is
schema-only because several tables contain personal, client, account, strategy
and transaction data.

## Evidence and restricted-data boundary

The user supplied the documentation on 2026-09-07. The first batch's source
page was last edited 2026-07-11; a continuation supplied on the same intake
date contains no page metadata, so its source edit date is unresolved. No
database query was run. Document-author identities and all row examples were
intentionally omitted. Physical DDL, cluster placement, access, ownership,
keys, retention, coverage, freshness and approved consumers remain unresolved.

Restricted fields include user/trader identities, client and book/account
identifiers, free-text alert/order messages, strategy names/configuration,
order/trade IDs, allocations and client segmentation/tier. Do not store their
values in this repository. Row samples, exports, cardinalities, joins or
behavioral aggregates require explicit owner/privacy/security authorization,
purpose limitation, minimization/redaction and output review. Metadata-only DDL
inspection is the default safe boundary.

The page describes `efx` as the consolidated ClickHouse destination for data
from the legacy Apama core and newer EFX++ core. In OneTick these reportedly
lived in `EFX` and `EFX_PLUS_PLUS`; ClickHouse adds `core_source` with reported
values `Apama` and `EFX++`. This migration/consolidation is not yet observed.

## Object index

Nine tables have schema descriptions:

| Object | Reported purpose |
|---|---|
| `t_alert_entry` | EFX alerts and closure state |
| `t_autohedger_config` | currency-to-AH/SOM/SOR strategy mapping |
| `t_auto_layoff_strategy_instance` | algorithmic-strategy state history |
| `t_autohedger_strategy_default_config` | default autohedger thresholds and sizing |
| `t_calendar_date` | working/non-working currency calendar dates |
| `t_client_order` | external-client order lifecycle |
| `t_client_trade` | e-commerce, inter-book and external-client trades |
| `t_core_price_filtered` | core-price calculation/protection settings |
| `t_currency` | currency-to-calendar and calculation conventions |

The migration notes also reference `t_rfs_rfq_quote`, `t_tca_order` and
`t_fads_deposit_order`, but do not provide their full schemas. They mention a
companion `vw_rfs_rfq_quote_with_state_int` view.

## Shared fields and time semantics

Most fully described tables include:

```text
ulid FixedString; time DateTime64; core_source LowCardinality(String)
capture_time DateTime64; reader_write_db_time DateTime64
write_time DateTime64
```

`capture_time` is collector capture, `reader_write_db_time` is database-send
time and `write_time` is ClickHouse write time. In
`t_auto_layoff_strategy_instance` and `t_core_price_filtered`, the source
dataview reportedly has no non-null event timestamp, so `time` is populated
from `capture_time`; it must not be interpreted as original business-event
time.

The source displays several parallel `+` marker columns without defining them.
They may describe availability by core/version rather than nullability. They
are not promoted to a physical constraint.

## Alerts and strategy configuration

### `t_alert_entry`

```text
ulid FixedString; time DateTime64; subject String; message String
severity Int64; category String; key String; closed Bool
closed_time DateTime64; created_time DateTime64; created_by String
service_name String; user String; id Int64; database_id Int64
service_id String; core_source LowCardinality(String)
capture_time DateTime64; reader_write_db_time DateTime64
write_time DateTime64; sending_time DateTime64
```

`time` is event time; `closed_time` is documented as UNIX-formatted closure
time; `created_time` is EFX++ alert creation time; `sending_time` is Kafka MDH
write time. `subject`, `message`, `created_by` and `user` are restricted. Alert
ID uniqueness, reopen/update history and latest-state reconstruction are
unresolved.

The source page dated 2026-07-11 annotates `capture_time` and
`reader_write_db_time` as changed, and `sending_time` as added, on 2026-07-25.
Those fields were future/postdated relative to the source edit date and their
actual deployment cannot be inferred.

### `t_autohedger_config`

```text
ulid FixedString; time DateTime64; currency LowCardinality(String)
ah_strategy_id Int64; som_strategy_id Int64; sor_strategy_id Int64
display Bool; updated_by String; strategy_order_initiator_id Int64
id Int64; core_source LowCardinality(String)
capture_time DateTime64; reader_write_db_time DateTime64; write_time DateTime64
```

The table maps a hedged currency to AH, SOM and SOR strategies. `display=true`
means active/available in the EFX++ Position Strategy blotter. The source says
MVP uses `DefaultAH`. Foreign-key targets and temporal/current-row selection
are not documented. `updated_by` is restricted identity/audit data.

### `t_auto_layoff_strategy_instance`

```text
ulid FixedString; time DateTime64; currency_pair String; currency String
strategy_name String; state String; paused String; paused_reasons String
core_source LowCardinality(String); capture_time DateTime64
reader_write_db_time DateTime64; write_time DateTime64
```

This is reported as parameter-change/state history. `strategy_name` is
trader-defined and `paused_reasons` may contain a comma-separated list; both
are restricted free-form operational data. `paused` is typed `String`, not
`Bool`. Stable instance ID, version ordering and change-vs-snapshot grain are
missing.

### `t_autohedger_strategy_default_config`

```text
ulid FixedString; time DateTime64; currency LowCardinality(String)
som_hedge_start_limit_long Int64; som_hedge_start_limit_short Int64
sor_hedge_start_limit_long Int64; sor_hedge_start_limit_short Int64
hedge_stop_limit_long Int64; hedge_stop_limit_short Int64
som_hedge_amount_pct Int64; sor_hedge_amount_pct Int64; timeout Int64
updated_by String; ah_target_position Int64; ah_strategy_id Int64; id Int64
core_source LowCardinality(String); capture_time DateTime64
reader_write_db_time DateTime64; write_time DateTime64
```

Start/stop thresholds and `ah_target_position` are reported in USD;
`*_amount_pct` are percentages and `timeout` is the delay between SOR orders,
with no time unit stated. These are sensitive execution/risk controls. No
validity interval, version key, units for every field or safe current-config
selection rule is supplied.

## Calendars and currency conventions

### `t_calendar_date`

```text
ulid FixedString; time DateTime64; calendar LowCardinality(String)
calendar_date Date32; description String; day_type String
day_of_week String; iso_day_of_week Int32; manual_override_kfi Bool
updated_by String; updated_at DateTime64; id String
core_source LowCardinality(String); capture_time DateTime64
reader_write_db_time DateTime64; write_time DateTime64
```

`day_type` is documented as `B` working and `H` non-working; the source uses
Cyrillic-looking `В` in prose, so the actual code point/value must be checked.
`iso_day_of_week` is 1..7. Calendar codes may differ from currency codes.
`manual_override_kfi` means EFX ignores KFI data for that day in favor of its
own setting. Calendar corrections and point-in-time/as-of behavior are
unresolved.

### `t_currency`

```text
ulid FixedString; time DateTime64; currency LowCardinality(String)
description String; use_rub_calendar_for_yields Bool
settlement_calendar String; day_convention Int64; ref_rate_offset Int64
booking_precision Int64; export_to_quik Bool; updated_by String
updated_at DateTime64; id String; core_source LowCardinality(String)
capture_time DateTime64; reader_write_db_time DateTime64; write_time DateTime64
```

`day_convention` is reported as days per year and currently 365, but mutable.
`ref_rate_offset` is the day offset from TOD (`1=TOM`, `2=SP`).
`booking_precision` controls rounding for Murex booking. The exact rounding
mode, calendar join key, convention effective dates and current-row rule are
not documented.

## Restricted order and trade lifecycle

### `t_client_order`

The reported fields are:

```text
ulid; time; submit_timestamp; symbol; base_currency; term_currency; currency
settlement_currency; product; side; order_price_near; order_price_far
order_base_quantity_near; order_term_quantity_near
order_base_quantity_far; order_term_quantity_far
qty_base_executed_near; qty_base_remaining_near
last_base_qty_executed_near; manual_amount; auto_amount
near_tenor; far_tenor; near_value_date; far_value_date; manual_book; type
avg_px_day; client_type; avg_trd_price_executed_near
avg_price_executed_near; last_price_executed_near
last_trd_price_executed_near; state; strategy; strategy_state; time_in_force
fixing_date; fixing_source; executed_by; extra_params; allocation_number
netting_option; sub_status; expire_time; execution; acceptance; accepted_by
gtc_cancel_timestamp; session; allocations; tier; ignore; qty_exec_day
is_final; owner; delivery_type; transport; message; source; client_account
has_ilp_trade_id; ilp_trade_id; id; client_user_id; client_order_id
efx_order_id; database_id; zri_check_id; core_source
capture_time; reader_write_db_time; write_time
```

Types are predominantly `String`, `Decimal`, `Date32`, `DateTime64`, `Bool`
and integer IDs; exact decimal precision and many nullability rules are absent.
Products include `SPOT`, `SWAP`, `FORWARD`, `OPT`; `side` is described from
the bank side except TWAP, where it is client-side. This exception makes
direction unsafe without product/strategy qualification.

The rows are lifecycle updates: cumulative, remaining and last-execution
quantities/prices coexist, and `is_final` marks a reported terminal update.
State domains, cancellation/correction behavior, deduplication, natural key and
latest-record ordering are not defined. `allocation_number` is typed `Bool`
but described as an allocation identifier; `expire_time` is a `String`, unlike
other timestamps. The source says `sub_status` variants but lists `cancel`
twice. These require physical/source-owner verification.

Identity/account/free-text fields in this table are restricted and must never
be copied into the repository.

### `t_client_trade`

```text
ulid; time; symbol; base_сurrency; term_сurrency; settlement_currency
product; side; quantity_base_executed_near; quantity_term_executed_near
near_tenor; far_tenor; near_value_date; far_value_date
price_executed_near; price_executed_far; source; type
fixing_source; fixing_date; sub_status; quoted_by; quote_type; tier
is_reciprocal; trader_price; strategy; swap_points; client_account; book
trader_price_modified_by; trader_price_modified_timestamp; extra_params
efx_order_id; client_order_id; execution_id; core_source
capture_time; reader_write_db_time; write_time
```

The identifiers `base_сurrency` and `term_сurrency` contain a Cyrillic `с` in
the supplied source. Do not silently replace it with Latin `c` before physical
DDL verification.

`side` is the bank side: client buy maps to `SELL`, client sell to `BUY`.
Reported trade `type` examples are `I`, `E`, `L`, `O`, `D`, `S`, covering
internal, external, internal-liquidity, layoff and inter-book flows; the list is
explicitly incomplete. The table mixes external-client and internal/inter-book
transactions, so `client_account` is not always an external client. Trade
prices, tiers, books, accounts, modifier/quoting identities and IDs are
restricted. Unique/correction/cancel semantics and joins to order updates are
unresolved.

## `t_core_price_filtered`

```text
ulid FixedString; time DateTime64; symbol String
min_spread Decimal; max_spread Decimal; sharp_move_diff UInt32
sharp_move_period UInt32; enabled Bool; large_lot_size Int64
fill_ratio Int64; skew_target_position Int64; updated_at DateTime64
updated_by String; id Int64; core_source LowCardinality(String)
capture_time DateTime64; reader_write_db_time DateTime64; write_time DateTime64
```

This table holds sensitive core-pricing/protection parameters. `min_spread` and
`max_spread` are in pips; `max_spread` is reported as retired. A price move of
`sharp_move_diff` percent over `sharp_move_period` seconds triggers alerting and
indicative pricing. `fill_ratio` is described like a fractional ratio but typed
`Int64`, which is suspicious. `large_lot_size` units are absent.

Migration notes say four OneTick fields were not moved because EFX retired them
and their historical values were constant: `VOLATILITYPERIOD=1800`,
`VOLATILITYINTERVAL=60`, `VOLATILITYSENSITIVITY=0`, `DECAYPARAMETER=1`. These
constants are reported migration facts, not a current physical schema.

## Partial migration-only contracts

- `t_rfs_rfq_quote`: ClickHouse reportedly replaces OneTick `STATE` plus
  `STATEDESCRIPTION` with enum `state_description`. View
  `vw_rfs_rfq_quote_with_state_int` reportedly adds the numeric `state` for
  compatibility. Full schema and enum map are absent.
- `t_tca_order`: OneTick `EXTRAPARAMS` was reportedly decomposed into
  `twap_interval`, `twap_start_time`, `twap_stop_time`, `twap_version`.
  Types, units and full schema are absent.
- `t_fads_deposit_order`: OneTick `SYMBOL` was reportedly omitted because the
  upstream field was always empty. Full schema is absent.

## Continuation: pricing, deposits, FADS and forward points

Evidence for this section is **reported** from the continuation supplied on
2026-09-07. It adds 22 `efx.*` table contracts and one contract labelled
`efx_t.fads_deposit_rfq`. No source-page date was included.

| Object | Reported purpose |
|---|---|
| `t_currency_pair_spec` | currency-pair display, precision and tenor settings |
| `t_currency_pnl` | currency strategy position and PnL history |
| `t_deposit_highway_price` | Highway interbank-deposit trader prices |
| `t_deposit_rfq` | trader-quoted deposit RFQ history |
| `t_deposit_trade` | deposit trade history |
| `t_efx_log` | unstructured EFX service events |
| `t_external_expert` | market-expert reference data |
| `t_fads_client_tier` | client connection/product tier mapping |
| `t_fads_deposit_order` | FADS-executed deposit order history |
| `t_fads_deposit_pricing` | manual/Highway deposit pricing by client/tier |
| `t_fads_deposit_pricing_tod` | TOD-adjusted form of deposit pricing |
| `efx_t.fads_deposit_rfq` | interbank-credit RFQ/block requests; database name unresolved |
| `t_fads_deposit_trade` | FADS-executed deposit trades |
| `t_fads_markup` | client/tier FADS price markups |
| `t_fads_standalone_order` | orders executed and checked by FADS |
| `t_fads_standalone_trade` | trades executed by FADS |
| `t_forward` | forward points from multiple sources |
| `t_forward_curve_percent` | manual/reference percentage-rate inputs |
| `t_forward_curve_points` | manual/reference/night forward-point configuration |
| `t_forward_points_blending_weight` | source weights for blended points |
| `t_forward_points_date` | final forward points with value dates/check status |
| `t_forward_points_detail` | yield-derived and selected forward-point detail |
| `t_holiday_calendar` | non-trading dates by currency |

The list contains 23 rows. The earlier partial contract for
`t_fads_deposit_order` is now expanded, while the singular heading
`t_forward_curve_point` is represented by its internal plural schema label
`t_forward_curve_points`. There are 22 newly distinct qualified objects: 21 in
`efx` plus the unresolved `efx_t` object.

### Pair configuration and PnL

`t_currency_pair_spec` reports:

```text
ulid; time; symbol; symbol_type; display_precision_multiplier
use_night_points; minor_decimals; display_decimals
display_small_quantity_indicator; price_precision
display_rate_check_difference; additional_pip_precision
display_figure_decimals; price_precision_swap
display_large_quantity_indicator; reuter_default_scaling
spot_adjustment_precision; ref_rate_offset; forward_adjustment_precision
display_large_spread_indicator; synthetic_pair; updated_by; updated_at; id
core_source; capture_time; reader_write_db_time; write_time
```

`symbol_type` values are `FX`, `PM`, `CC`. Several documented domains are
historical observations (“over three years”), not invariants. Fields
`display_rate_check_difference`, `additional_pip_precision` and
`synthetic_pair` are reported as retired. The page describes
`display_precision_multiplier=4` as multiplying by 10 in its example, which is
dimensionally unclear. `spot_adjustment_precision` and
`forward_adjustment_precision` are called divisors but examples imply powers
of ten. These rules require owner/DDL verification.

`t_currency_pnl` reports:

```text
ulid; time; currency; cost; position_value; position
realised_pnl; unrealised_pnl; pnl; realised_desk_pnl; realised_sales_pnl
book; mdc_extra_params; pos_price; pip_pl; last_trade_id
core_source; capture_time; reader_write_db_time; write_time
```

Apama rows use `capture_time` as `time`; EFX++ rows use original event time.
`realised_pnl = realised_desk_pnl + realised_sales_pnl` and
`pnl = realised_pnl + unrealised_pnl` are reported formulas. `pos_price` uses
`abs(cost/position)` for EUR/GBP/AUD and `abs(position/cost)` otherwise;
zero-denominator and currency/unit conventions are absent. `pip_pl` divides
unrealized PnL by currency booking precision. Book, PnL and technical last-trade
IDs are restricted; the source explicitly warns that `last_trade_id` need not
join to the listed trade tables.

### Deposit price, RFQ and trade contracts

`t_deposit_highway_price` fields are:

```text
ulid; time; symbol; tenor; ask_price; bid_price
ask_price_tod; bid_price_tod; volume; sequence; maturity_date
core_source; capture_time; reader_write_db_time; write_time
```

It stores Highway prices used alongside manual trader prices for interbank
credit. TOD variants recalculate tenors older than ON when the client changes
fund delivery to today. Price/rate units, book sequence scope and selection
between manual/Highway sources are unresolved.

`t_deposit_rfq` fields are:

```text
ulid; time; updated; time_of_initial_quote; currency; status; volume; term
time_of_expiration; maturity_date; frequency; withdrawn
core_rate; fund_rate; rec_rate; sales_rate; max_rate_status; mark_up; source
deposit_allocations; allocation_number; suggested_ttl; account; account_type
limit_check_status; client_name; is_rfq; tier; is_public_deal; owner; user_msg
product; rej_reason; id; order_id; request_id; sender_sub_id; calc_id
core_source; capture_time; reader_write_db_time; write_time
```

Frequency values are `At the end`, `5-th working day`, `Monthly`; product is
reported as `Deposit` or `Deposit NR`. `id` resets on reconnect and is not a
stable key. `max_rate_status` is explicitly unresolved in the source.
Allocations, account/client/user identity, messages, rejection reason, rates,
margin, limits and request/order/calculation IDs are restricted.

`t_deposit_trade` fields are:

```text
ulid; time; currency; amount; term; settlement_date; client_name; withdrawn
core_rate; sales_rate; mark_up; source; frequency; quote; tier; confirmed_by
modified_by; is_public_deal; sbbol_status; product; account_type
group_order_amount; account; user_note; trade_id; order_id; calc_id; efx_db_id
core_source; capture_time; reader_write_db_time; write_time
```

`quote` is `RFS`/`RFQ`; `sbbol_status` examples include accepted/sent/rejected.
All client/account/user/note identifiers and transaction/rate values are
restricted. Trade revision/cancellation and public-deal publication rules are
not established.

The source also labels an object `efx_t.fads_deposit_rfq`; this exact database
and object spelling is retained pending DDL verification. Its fields are:

```text
ulid; time; updated_at; time_of_init_quote; time_of_expiration; currency
volume; product; status; source; start_date; trade_date; maturity_date; term
core_rate_bid; core_rate_offer; sales_markup_bid; sales_markup_offer
sales_rate_bid; sales_rate_offer; early_repay; rollover; is_rfq; owner
reject_reason; client_name; client_side; account; dealer_code; account_type
tier; user_msg; ibl_mx_book; order_id; request_id; id
core_source; capture_time; reader_write_db_time; write_time
```

Products are `MBK` and `BLOCK`; `client_side` is `ASK=1`, `BID=2` with the
source equating ASK to buy and BID to sell. The sales-rate formulas are marked
as assumptions in the source and are not promoted to verified logic.

### FADS client, pricing and deposit lifecycle

`t_fads_client_tier` fields are:

```text
ulid; time; symbol; tier; product; channel_key; location; updated_by
client_id; id; core_source; capture_time; reader_write_db_time; write_time
```

It maps client/FIX connection and product to a tier; `location` supports metals
pricing/booking. Every value-level field is restricted client segmentation and
connectivity metadata.

`t_fads_deposit_order` fields are:

```text
ulid; time; currency; product; quantity; core_rate; sales_rate; sales_markup
tenor; start_date; trade_date; value_date; ibl_mx_book; client_name; source
early_repay; tier; account_type; account; client_side; rollover; state; status
executed_by; execution; submit_time; order_id; id; ref_trade_id; dealer_code
core_source; capture_time; reader_write_db_time; write_time
```

`dealer_code` is reported populated since 2026-03-16. The source says the
database may spell parent trade ID `redTradeId`, conflicting with
`ref_trade_id`. `execution` is a `DateTime64`, not an execution category.
Order lifecycle/current-state selection is unresolved.

`t_fads_deposit_pricing` and `t_fads_deposit_pricing_tod` share:

```text
ulid; time; symbol; tenor; tier; volume; client
manual_bid; manual_offer; manual_weight; highway_weight; id
core_source; capture_time; reader_write_db_time; write_time
```

The non-TOD table also reports `updated_by`. `client` enables client-specific
pricing that overrides the tier default; values and identifiers are therefore
strictly restricted. Both weights are Boolean, so their exact blending rule
and coexistence constraints need verification.

`t_fads_deposit_trade` fields are:

```text
ulid; time; currency; term; trade_date; start_date; maturity_date
volume; end_volume; core_rate; sales_rate; sales_markup; source; tier; quote
product; rollover; early_repay; confirmed_by; modified_by; ibl_mx_book
client_side; client_name; user_note; account; account_type
id; trade_id; order_id; ref_trade_id
core_source; capture_time; reader_write_db_time; write_time
```

`end_volume` is principal plus interest. `order_id` reportedly joins the FADS
deposit-order identifier. Join uniqueness, rollover chains and trade revisions
remain unresolved; all client/user/account/comment/rate values are restricted.

`t_fads_markup` fields are:

```text
ulid; time; symbol; volume_band; enabled; tenor; tier; client
bid_spd; ask_spd; bid_bp; ask_bp; target_spread
tolerance_inner; tolerance_outer; type_of_pricing; strategy
updated_by; updated_at; id; core_source
capture_time; reader_write_db_time; write_time
```

`time` substitutes `capture_time`. Margins are represented both in pips and
percent; `target_spread` is described as a pip sales spread. Client-specific
markup, tolerances and strategy values are sensitive pricing controls.

### FADS standalone orders and trades

`t_fads_standalone_order` is a wide lifecycle table. Reported field groups:

```text
identity/time: ulid, time, updated_at, id, client_order_id, trade_id
instrument: symbol, base_ccy, settlement_сurrency, security_type, uom
quantity: qty_executed, qty_executed_oz, qty_term, qty_term_executed,
  qty_term_executed_2, last_qty, quantity, quantity_oz
price: price, price_oz, price_far_leg, trader_price, trader_swap_rate,
  trader_spot_price, sales_spot_price, swap_rate, last_swap_rate,
  last_px, last_px_2, mark_up, forward_points, mark_up_points, tier_price
dates/product: tenor, tenor_far_leg, value_date, value_date_far_leg,
  fixing_date, fixing_source, time_in_force, type
payment: pi_source, pi_source_2, pi_accept, pi_accept_2,
  pi_target, pi_target_2, delivery_type, netting
state/routing: state, status, bank_side, client_side, target_system,
  fix_session, udf_fields, tier, spot_tier, reject_reason_text,
  reject_details, efx_source, client_comp_id
restricted party IDs: account, tb_code, dealer_code, efx_dealer_id,
  cpcl_trader_id
ingestion: core_source, capture_time, reader_write_db_time, write_time
```

The identifier `settlement_сurrency` contains Cyrillic `с`. State and status
have overlapping FIX-like domains but are not identical. Direction is bank-side
for `bank_side`; `client_side` applies to base currency and to the far swap leg,
with money-market products reportedly only `SELL`. Precious-metal quantities
may use currency, grams or troy ounces. Payment-instruction and trader/client
identifiers are restricted.

`t_fads_standalone_trade` reports:

```text
ulid; time; updated_at; symbol; ccy; settlement_сurrency; term_ccy
exec_price; exec_price_oz; exec_price_far_leg; trader_price
trader_spot_price; sales_spot_price; exec_swap_rate; forward_points
exec_quantity; exec_quantity_oz; exec_term_quantity
value_date; value_date_far_leg; tenor; tenor_far_leg; time_in_force
fixing_date; fixing_source; mx_book; send_trade_event; uom; quote; bank_side
account_type; accepted_by_efx; target_system; agg_ord_num; fix_session
security_type; inpt_src; account_name; tier; spot_tier; netting
delivery_type; trade_type; is_aggregate; is_reciprocal; efx_source
client_side; location; account; client_order_id; fads_trade_id
fads_order_id; cpcl_trader_id; core_source
capture_time; reader_write_db_time; write_time
```

`accepted_by_efx` is a numeric delivery state (`0` new/default, `1` send error,
`2` sent/pending terminal response, `3` rejected, `4` filled), not a user.
Aggregate/single-trade update semantics, exact quantity units and linkage to
orders require verification. Client/session/account/book/trader IDs and price
values are restricted.

### Unstructured log

`t_efx_log` reports:

```text
ulid FixedString(26); time DateTime64(9,'Europe/Moscow')
service LowCardinality(String); module LowCardinality(String)
tag LowCardinality(String); event_id Int64
event_type LowCardinality(String); event JSON()
kafka_time DateTime64(6,'Europe/Moscow')
write_time DateTime64(6,'Europe/Moscow')
```

`event` is an arbitrary serialized C++ structure and may contain credentials,
personal/client data, payloads or internal topology. Do not sample, export,
index or preserve it during inventory. Even `tag`, `event_type` and cardinality
checks need bounded output review. `event_id` is unique only within a service.

### Expert and forward-point contracts

`t_external_expert` fields are `ulid`, `time`, `currency_pair`,
`currency_pair_id`, `expert_name`, `state`, `timestamp`, `core_source`,
`capture_time`, `reader_write_db_time`, `write_time`. `time` substitutes
collector capture; `timestamp` is add/change time; state values are `0..3` but
meanings are absent. Only EFX++ is reported. Expert names are internal reference
metadata and should not be copied without owner approval.

Forward-point objects report:

```text
t_forward:
  ulid, time, symbol, source, tenor, mat_date, mat_date_ts,
  bid_forward_points, ask_forward_points, core_source,
  capture_time, reader_write_db_time, write_time

t_forward_curve_percent:
  ulid, time, currency, tenor, manual_bid_pct, manual_ask_pct,
  ref_year_bid_pct, ref_year_ask_pct, ref_year_check, enabled,
  updated_by, updated_at, id, core_source,
  capture_time, reader_write_db_time, write_time

t_forward_curve_points:
  ulid, time, symbol, tenor, ref_day_check, ref_day_ask_pts,
  ref_day_bid_pts, enabled, manual_ask_pts, manual_bid_pts,
  night_ask_pts, night_bid_pts, updated_at, updated_by, id,
  core_source, capture_time, reader_write_db_time, write_time

t_forward_points_blending_weight:
  ulid, time, id, symbol, tenor, weight Decimal(38,2), source,
  core_source, capture_time, reader_write_db_time, write_time

t_forward_points_date:
  ulid, time, symbol, blended_ask, blended_bid, indicative, tenor,
  days_maturity, start_date, maturity_date, ask_out_of_range,
  bid_out_of_range, alert_id, core_source,
  capture_time, reader_write_db_time, write_time

t_forward_points_detail:
  ulid, time, currency_pair, tenor, final_bid, final_ask,
  yield_bid_pct, yield_ask_pct, date_start, date_maturity,
  day_count, type, source, id, core_source,
  capture_time, reader_write_db_time, write_time
```

Reported source domains differ by core: Apama examples include
`FiltBlended`, `Synthetic`, `ReutersSubscriptionManager`; EFX++ examples include
`Final`, `Yield` and a planned `Highway`. `t_forward` excludes manual source.
The singular section heading `t_forward_curve_point` conflicts with plural
schema label `t_forward_curve_points`.

Before 2023-07-29 the blending-weight dataview reportedly emitted all sources
with active weight 1 and inactive weight 0; afterward it emits only the active
source with weight 1. This is a representation change, not proof that weights
are always binary in physical history. `t_forward_points_date.indicative` is
reported always false currently; `alert_id` is meaningful in the old version
but zero in the newer version pending an EFX++ alert analogue. Pricing inputs,
manual values, source weights and thresholds are restricted strategy data.

`t_holiday_calendar` fields are `ulid`, `time`, `currency`, `is_weekend`,
`holiday_date`, `core_source`, `capture_time`, `reader_write_db_time`,
`write_time`. `time` substitutes capture. `is_weekend=1` means weekend and
`0` means holiday. Relationship and precedence versus `t_calendar_date` and KFI
overrides are unresolved.

## Further execution and strategy continuation

An additional continuation supplied on 2026-09-07 adds 41 reported tables for
ILP matching, manual pricing, market state, RFQ, SOM/SOR and generic strategy
lifecycle, TCA lineage, client/trader price bands and yield curves. Because the
contracts are large and uniformly restricted, their canonical schema catalog is
maintained in
[EFX execution, market-state and strategy contracts](efx_execution_strategy.md).
Its source-page date was not included.

## Deduplication and compatibility views

A further continuation supplied on 2026-09-07 adds 20 reported parameterized
views over configuration, calendar, client trade, deposit/FADS, market-state
and RFQ contracts. Their canonical catalog is
[EFX deduplication and compatibility views](efx_views.md). The views inherit
all source-table restrictions, and their undocumented survivor/version rule is
not yet a point-in-time-safe deduplication contract.

## Verification priorities

1. Obtain owner/privacy/security approval before any row-level inspection;
   begin with bounded metadata-only DDL.
2. Confirm the Apama/EFX++ consolidation, `core_source` population, migration
   cutover and overlap/duplicate rules.
3. Establish exact field types, nullability, keys, engines, TTL, version order
   and current-state reconstruction for configuration and lifecycle tables.
4. Resolve event/capture/Kafka/write time semantics and the postdated
   2026-07-25 alert-field annotations.
5. Qualify order/trade side conventions, IDs, state transitions,
   cancellation/correction semantics, signed quantities and joins.
6. Establish calendar/current-config as-of rules and calculation units without
   exposing user/audit values or strategy settings.
7. Record owners, entitlements, retention and approved aggregate-only downstream simulation or
   research use before dataset promotion.
8. Resolve the `efx_t.fads_deposit_rfq` database name and the singular/plural
   forward-curve-points object name without assuming either is a typo.
9. Keep `t_efx_log.event`, client/account/user IDs, PnL/books, payment
   instructions and pricing/markup/configuration values outside inventory
   queries unless separately authorized and redacted.
10. Apply the same boundary to the execution/strategy continuation, especially
    order/trade lineage, counterparties, market-state thresholds and manual
    pricing.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
