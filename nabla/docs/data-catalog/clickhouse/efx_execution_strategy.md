# ClickHouse `efx`: execution, market-state and strategy contracts

Status: all 41 table contracts on this page are **reported** from an internal
documentation continuation supplied on 2026-09-07. Its source-page date was
not included. None has been observed from ClickHouse.

This page extends the [main `efx` catalog](efx.md). No database query was run;
all row examples and personal/client/account values were omitted. Physical DDL,
engines, keys, access, ownership, coverage, retention, freshness and approved
consumers remain unresolved.

## Restricted-data boundary

These tables expose internal/external order and execution identifiers,
counterparties, client accounts, user/trader identities, books, free text,
positions/PnL, provider routing and confidential pricing/risk/strategy
parameters. Store schema metadata only. Row samples, values, cardinalities,
joins or behavioral aggregates require explicit owner/privacy/security
authorization, purpose limitation, minimization/redaction and output review.

Manual prices, market-state thresholds, SOR/SOM configuration, markups and
Highway adjustments are sensitive trading logic. `extra_params`, comments,
status reasons and request messages are unstructured and must not be sampled
during inventory.

## Object index

| Area | Tables |
|---|---|
| Matching and timing | `t_ilp_trade`, `t_latency` |
| Manual pricing | `t_manual_forward_point`, `t_manual_price`, `t_manual_spot_price` |
| Market state | `t_market_state`, `t_market_states_config`, `t_market_states_config_tier`, `t_market_states_expert`, `t_market_states_history`, `t_market_states_liquidity_history`, `t_market_states_volatility_history`, `t_referee_history` |
| Position/RFQ | `t_position_transfer_service_data`, `t_quote_status`, `t_rfs_rfq_quote`, `t_rfs_rfq_quote_market_price` |
| SOM configuration/state | `t_som_benchmark_strategy`, `t_som_child_config`, `t_som_parent_config`, `t_som_strat_calc_child_ui`, `t_som_strat_calc_parent_ui`, `t_som_strategy_template` |
| SOR orders/executions | `t_sor_child_order`, `t_sor_execution`, `t_sor_lazy_execution`, `t_sor_lazy_order`, `t_sor_parent_order` |
| Generic strategy flow | `t_strategy_child_order`, `t_strategy_config`, `t_strategy_parent_order`, `t_trade_algo` |
| TCA lineage | `t_tca_order`, `t_tca_trade` |
| Adjustments/reference | `t_trader_adjustment_detail`, `t_value_date` |
| Client/trader pricing | `t_volume_band_pricing_mm`, `t_volume_band_pricing_non_ref`, `t_volume_band_pricing_ref`, `t_volume_band_pricing_trader` |
| Yield inputs | `t_yield_curve_detail` |

Most tables also report `ulid`, `time`, `core_source`, `capture_time`,
`reader_write_db_time` and `write_time`. `core_source` is documented as
`Apama`/`EFX++`. Several tables substitute `capture_time` for missing upstream
event time; this is called out below and must not be treated as business time.

## Matching, latency and manual prices

### `t_ilp_trade`

```text
ulid; time; symbol; quantity; aggressive_side
sell_order_type; buy_order_type; price
trade_id; sell_order_id; buy_order_id
core_source; capture_time; reader_write_db_time; write_time
```

This is matching detail for the internal liquidity pool. `aggressive_side` is
relative to current open position. Order types include SOR/SOM, client,
trader-tier and lazy orders. Trade/order IDs and matched prices are restricted;
uniqueness, partial-fill linkage and side conventions need verification.

### `t_latency`

```text
ulid; time; no; max; min; n9999; count; description; duration; mean; id
core_source; capture_time; reader_write_db_time; write_time
```

`time` substitutes capture. `max`, `min` and `n9999` are reportedly
milliseconds within a bucket; `count` is observation count; `duration` is
currently hard-coded to 10,000 ms. Most meanings are explicitly awaiting EFX
clarification. Bucket boundaries, percentile algorithm and `no` are unresolved.

### Manual price tables

```text
t_manual_forward_point:
  ulid, time, symbol, tenor, bid_points, ask_points,
  night_ask_pts, night_bid_pts, ref_day_bid, ref_day_ask,
  ref_day_check, enabled, timestamp_orig, id,
  core_source, capture_time, reader_write_db_time, write_time

t_manual_price:
  ulid, time, symbol, volume, manual_bid_price, manual_ask_price,
  max_skew_pct, updated_by, updated_at,
  pingpong_min_spread, pingpong_max_spread, id, tier,
  core_source, capture_time, reader_write_db_time, write_time, sending_time

t_manual_spot_price:
  ulid, time, updated_timestamp, symbol, bid_quantity, ask_quantity,
  ask, bid, id, core_source, capture_time, reader_write_db_time, write_time
```

Manual forward points include per-working-day reference adjustments and a
reference-check flag. Manual spot `time` substitutes capture. The source marks
`tier` and `sending_time` in `t_manual_price` as added on 2026-07-25 and two
ingestion fields as changed that day; deployment is unresolved because this
continuation has no dated page metadata. Manual values, skew and Ping-Pong
spreads are restricted pricing controls.

## Market-state subsystem

```text
t_market_state:
  ulid, time, market_state, description, updated_by, id,
  core_source, capture_time, reader_write_db_time, write_time

t_market_states_config:
  ulid, time, symbol, require_confirmation_to_disable_ping_pong,
  enable_ping_pong_pricing, updated_by, market_state_id, id,
  core_source, capture_time, reader_write_db_time, write_time

t_market_states_config_tier:
  ulid, time, symbol, tier, wait_time_before_relax_sec, relax_time_sec,
  enable_indicative_pricing, updated_by, market_state_id, id,
  core_source, capture_time, reader_write_db_time, write_time

t_market_states_expert:
  ulid, time, symbol, expert_name, is_external, enabled,
  timeout_millisec, description, hw_field, hw_source, updated_by, id,
  core_source, capture_time, reader_write_db_time, write_time

t_market_states_history:
  ulid, time, symbol, tier, market_state, return_I, r_i_interval,
  q_1_left, q_2_left, q_3_left, q_1_right, q_2_right, q_3_right,
  vwap_bid_calculated, vwap_ask_calculated,
  vwap_bid_threshold, vwap_ask_threshold,
  vwap_low_amount, vwap_high_amount, vwap_mid_amount,
  comment, updated_by, id, core_source,
  capture_time, reader_write_db_time, write_time

t_market_states_liquidity_history:
  ulid, time, symbol, tenor, signal,
  vwap_bid_calculated, vwap_ask_calculated,
  vwap_bid_threshold, vwap_ask_threshold,
  vwap_low_amount, vwap_high_amount, vwap_mid_amount,
  comment, updated_by, id, core_source,
  capture_time, reader_write_db_time, write_time

t_market_states_volatility_history:
  ulid, time, symbol, tier, signal, return_i, r_i_interval,
  q_1_left, q_2_left, q_3_left, q_1_right, q_2_right, q_3_right,
  comment, updated_by, id, core_source,
  capture_time, reader_write_db_time, write_time

t_referee_history:
  ulid, time, symbol, tier, current_market_state_id,
  previous_market_state_id, source, comment, updated_by, id,
  core_source, capture_time, reader_write_db_time, write_time
```

The state reference reports IDs 0..3 but does not provide a stable semantic map
beyond labels. Tier configuration covers `TRADER5`..`TRADER8`;
`wait_time_before_relax_sec` is explicitly unclear. Market-state transitions
can enable Ping-Pong or indicative pricing and may require trader confirmation.
Quantiles, VWAP thresholds and expert inputs are sensitive protection logic.

`t_market_states_history.id` is reportedly a string combining a liquidity or
volatility prefix with an ID; the two specialized histories use integer
surrogate IDs. Volatility `tier` is reportedly always empty. Calculation
versions, window alignment, transition ordering and comments are unresolved.

## Position transfers and quote lifecycle

`t_position_transfer_service_data` fields are `ulid`, `time`, `trade_id`,
`symbol`, `base_currency`, `term_currency`, `from_book`, `to_book`,
`base_amount`, `term_amount`, `comment`, plus shared source/ingestion fields.
It covers transfers from autohedger to manual book and futures-interest
transfers to the STIR desk. Books, amounts, IDs and comments are restricted.

`t_quote_status` is a wide client RFQ snapshot/update contract. Field groups:

```text
identity/time: ulid, time, time_of_expiration, updated_at, quote_req_id
instrument/client: symbol, currency, book, tier, spotTier, account,
  client_name, client_source, client_type, dealer_code, owner,
  sender_comp_id, sender_sub_id, tb_code
dealer/sales/trader prices: dealer_sales_*, dealer_quoted_*, sales_*, trader_*
markups: markup_abs_*, markup_far_abs_*, markup_pct_*, markup_far_pct_*
amounts/product: bid/offer_independent_amount, dealer_*_independent_amount,
  order_qty, order_qty2, order_qty_oz, trader_volume, calendar_days,
  tenor_value, tenor_value2, security_type, unit_of_measure
state/checks: order_side, side, status, rfs_rfq_check, rfq_reason,
  is_csa, is_fwd_ndf, is_mnl, is_resident, no_allocs,
  zri_check_status_buy, zri_check_status_sell, streaming_quote_duration
free text/routing: dealer_comment, fx_note, text, fwd_book, settl_date,
  settl_date2
core_source; capture_time; reader_write_db_time; write_time
```

Four percentage-markup fields are explicitly planned, not currently present.
The table includes client residency, credit/security-check results, accounts,
user IDs and comments and is strictly restricted.

`t_rfs_rfq_quote` reports quote/product/value dates and amounts, state,
forward points, TTL/expiry, credit-check/RFQ fields, books, tier, client/account,
user message, allocation/request/order IDs and shared ingestion fields.
`product_type` maps both 1 and 4 to `SPOT`, an unresolved conflict.
`state_description` is typed `Int32` despite a string domain. `created_at_ms`
is described both as seconds and milliseconds. These prevent safe lifecycle
interpretation without DDL/owner verification.

`t_rfs_rfq_quote_market_price` contains near/far trader/reference prices and
forward points, volume bands, switch/got-price flags, `request_id` and shared
fields. Almost every business field is explicitly “awaiting clarification”; it
must not be treated as a deposit-trade contract merely because of its source
heading description. Request IDs can embed account/context and are restricted.

## SOM configuration and state

The SOM family contains live strategy state, external top-of-book values,
positions, PnL, thresholds, stop loss, order sizing/randomization, benchmark
VWAP, margins, provider and creator identities. Key relationships are:

- `t_som_parent_config.id` -> `t_som_child_config.parent_id`;
- child config -> `t_som_strat_calc_child_ui.som_child_config_id`;
- parent config -> `t_som_strat_calc_parent_ui.som_parent_config_id`.

`t_som_benchmark_strategy` and `t_som_strategy_template` are wide legacy/live
contracts. Common fields include symbol, strategy name, schedule/time-in-force,
side, target provider/tenor, benchmark volumes/price, margins/slippage,
price-change and position thresholds, stop loss, order volume/randomization,
timeouts, state/status, positions/PnL, user/update identity and shared ingestion
fields. Several fields are documented as disappearing when Apama is retired.

`t_som_child_config` adds external venue instrument, iceberg, distance,
randomization and amend/submit controls. `t_som_parent_config` holds benchmark,
child volume, name/mode, deletion protection, timeout and cut-off. Its
`sending_time` is annotated as added 2026-07-25. UI tables use capture as
`time`; child exposes external bid/ask and child-config ID, while parent exposes
state-update time, state, benchmark VWAP and parent-config ID.

All values in this family are restricted execution strategy/configuration.

## SOR order and execution lineage

```text
t_sor_child_order:
  ulid, time, create_timestamp, broker_md_sent_time, symbol,
  settlement, settlement_date, parent_strategy, strategy,
  last_executed_quantity, forward_points_adjustment, state, status,
  time_in_force, provider_name, side, quantity, quantity_executed,
  term_quantity_executed, limit_price, price_executed,
  id, order_id, client_order_id, lp_order_id, parent_order_id, provider_id,
  exch_recv_time, exch_send_time, efx_recv_time, efx_send_time,
  core_source, capture_time, reader_write_db_time, write_time

t_sor_execution:
  ulid, time, amount, side, rate, counter_party,
  sending_time_to_efx, transaction_time,
  trade_id, execution_id, id, child_order_id,
  core_source, capture_time, reader_write_db_time, write_time

t_sor_lazy_execution:
  ulid, time, fill_number, quantity, price, execution_id, order_id,
  core_source, capture_time, reader_write_db_time, write_time

t_sor_lazy_order:
  ulid, time, modification_time, creation_time, symbol,
  quantity, cum_qty, leaves_qty, last_qty, average_price, last_price,
  limit_price, trader_book, state, side, benchmark, spread, vwap_peg,
  placed_by, cancelled_by, order_id,
  core_source, capture_time, reader_write_db_time, write_time

t_sor_parent_order:
  ulid, time, create_timestamp, currency_pair, order_currency,
  time_in_force, value_date, state, status, side,
  order_price, price_executed, quantity, quantity_executed,
  term_quantity_executed, strategy, hedge_reason, extra_params_str,
  id, order_Id, core_source, capture_time, reader_write_db_time, write_time
```

Child/parent tables are lifecycle updates, with cumulative and last values.
`side` is bank-side. Child rows link by `parent_order_id`; executions link by
`child_order_id`; ILP may use child `id`. Exchange/EFX timestamp tags differ by
venue. `t_sor_lazy_order.state=3` is undocumented; `spread` is legacy and
scheduled for Apama retirement. Provider/counterparty, IDs, books, users,
prices and quantities are restricted.

## Generic strategy, TCA and adjustment lineage

`t_strategy_child_order` contains instrument/side, forward points, order/last/
average prices, cumulative/order/last quantities, iceberg settings, settlement,
status/reason/time-in-force, send/transact times, venue/instrument/strategy and
parent/child/client order IDs plus shared ingestion fields.

`t_strategy_config` is a key/value parameter table with `key_orig`, `value`,
`strategy`, `parameter`, `description`, `value_type`, edit/display flags,
update identity/time and ID. `value_type` includes integer, time, decimal,
string, boolean and percentage variants while `value` remains String. Values
are restricted configuration and require typed parsing.

`t_strategy_parent_order` holds symbol, side, executed price, ordered/executed
quantity, trader, status/reason, sending time, system/strategy and parent-order
IDs. `t_trade_algo` holds bank/Murex side, value date, execution/average price,
remaining/cumulative/executed base and term quantities, trade type/reason,
from/to books, user/time and order/trade/execution IDs. Fields `tenor_near Bool`,
`is_aggregated String` and `sending_time` are annotated added 2026-07-25;
`tenor_near Bool` is a type/description conflict.

`t_tca_order` decomposes TWAP interval/start/stop/version from former extra
parameters and links to client-order IDs. `t_tca_trade` records partial
execution price/quantity, manual/final flags, venue and IDs linking to ILP,
client orders, SOR child orders and client trades. These joins are reported,
not verified; TCA rows and IDs are restricted.

`t_trader_adjustment_detail` fields are currency pair, trader tier, volume,
Highway bid/ask adjustment and final bid/ask spread, plus shared fields.
`time` substitutes capture. Final spread is reportedly Highway adjustment plus
the trader-price-reference spread. Rounding, source snapshot and effective
time are absent; values are restricted pricing logic.

## Value dates, price bands and yield curve

`t_value_date` maps `(symbol, tenor)` to `value_date`; `time` substitutes
capture. `sending_time` is annotated added 2026-07-25. Calendar source,
corrections and as-of selection are unresolved.

```text
t_volume_band_pricing_mm:
  ulid, time, updated_at, symbol, volume, tenor, tier, spread, updated_by, id,
  core_source, capture_time, reader_write_db_time, write_time

t_volume_band_pricing_non_ref:
  ulid, time, symbol, tenor, ask_pct, bid_pct, ask_on, bid_on,
  ask_spread, bid_spread, enabled, tier, updated_at, updated_by, id,
  core_source, capture_time, reader_write_db_time, write_time

t_volume_band_pricing_ref:
  same as non_ref plus volume

t_volume_band_pricing_trader:
  ulid, time, symbol, volume, tier, tenor, ah_pause_indicative,
  non_arbitrage, min_spread, max_spread, ask_spread, bid_spread,
  enabled, spread, skew, hw_adjustment_ask, hw_adjustment_bid,
  ref_adjustment_*_bracket_left, ref_adjustment_*_bracket_right,
  hw_adjustment_field_ask, hw_adjustment_field_bid, hw_adjustment_source,
  updated_at, updated_by, id,
  core_source, capture_time, reader_write_db_time, write_time
```

These are confidential client/trader pricing controls. Money-market spread is
a deposit sales markup; non-reference and reference tables separate tenor
classes; trader rows transform core to trader price. Exact precedence,
overlapping bands, interval inclusivity, units, versioning and current-record
selection are not defined.

`t_yield_curve_detail` reports `currency`, `tenor`, final/highway/blended
bid/ask rates, reference-use flags, start/maturity dates, day count,
deliverable/NDF type, source, ID and shared ingestion fields. `time` is
currently second precision with a planned nanosecond change. Inputs reference
the forward-curve-percent contract, but snapshot/as-of join, weighting,
day-count convention and effective version are unresolved.

## Verification priorities

1. Metadata-only DDL to confirm all 41 names, types, engines, keys, TTL and
   dependencies before any value-level work.
2. Owner/privacy/security approval before restricted rows, joins or aggregates;
   exclude all unstructured text/extra-parameter fields by default.
3. Establish lifecycle keys, version ordering, cancellation/correction and
   current-state rules across client, ILP, SOR, SOM, generic strategy and TCA.
4. Reconcile bank/client/aggressive side semantics and base/term/far-leg units.
5. Define causal ordering and clock domains for exchange, EFX, collector,
   Kafka and write timestamps, including capture-substituted event time.
6. Version market-state, manual-price, strategy and volume-band configurations
   with effective intervals and accountable owners.
7. Resolve source defects: duplicated SPOT product codes, numeric/string state,
   seconds/ms conflict, `return_I` casing, `order_Id`, `spotTier`, future
   fields, and `tenor_near Bool`.
8. Establish exact pricing/quantity/rate units, rounding and point-in-time
   lineage before any downstream research or simulation use.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
