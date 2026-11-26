# ClickHouse database `murex`

Status: all 13 schemas and coverage statements are **reported** from internal
documentation; none was newly observed from ClickHouse in this intake.

## Evidence and use boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-08-20. Document-author identities and row examples were omitted.
No query was run. Physical DDL, cluster placement, access, ownership, engines,
keys, actual coverage/freshness, retention and approved consumers remain
unresolved.

The database contains internal Murex market, curve and model outputs. Curve
settings, model parameters, spreads and derived prices/volatilities are
commercially sensitive. This catalog records schema metadata and reported
coverage only; it does not authorize value sampling, export, redistribution or
trading/model use.

A previously bounded inventory established only that `murex.t_rate_curve` was
present and mapped by an installed utility. That observation does not verify
the schema or coverage reported here.

## EOD/IDAY coverage model

The source distinguishes end-of-day (`EOD`) snapshots from intraday (`IDAY`)
delivery. All dates below are reported, not observed:

| Table | Reported EOD coverage | Reported IDAY coverage |
|---|---|---|
| `t_bond_price` | 2024-04-08..2025-11-16 | from 2025-11-17 |
| `t_forex_smile` | 2012-01-01..2025-11-16 | from 2025-11-17 |
| `t_forex_spot` | 2012-01-01..2025-11-16 | from 2025-11-17 |
| `t_forex_volatility` | 2012-01-01..2025-11-16 | from 2025-11-17 |
| `t_gmp_hyphyp_matrices` | 2024-10-21..2025-11-16 | from 2025-11-17 |
| `t_inflation_curve` | 2021-02-15..2025-11-16 | from 2025-11-17 |
| `t_rate_cap_smile` | 2012-01-01..2025-11-16 | from 2025-11-17 |
| `t_rate_cap_vol` | none stated | from 2025-11-17 |
| `t_rate_curve` | 2012-01-01..2025-09-30 | from 2025-10-01 |
| `t_rate_inflation_cap_smile` | none stated | from 2025-11-17 |
| `t_rate_inflation_cap_vol` | none stated | from 2025-11-17, but page says data absent |
| `t_rate_swaption_smile` | none stated | from 2025-11-17 |
| `t_rate_swaption_vol` | 2012-01-01..2025-11-16 | from 2025-11-17 |

“From” means the documentation's claim as of its 2026-08-20 edit date, not an
open-ended guarantee to the current date. EOD and IDAY rows need an explicit
mode discriminator or a time/cadence inference rule; no such field is present.

## Shared fields and time semantics

Every table reports `ulid FixedString(26)`, `time DateTime64`, `book_date
Date32`, `reader_write_db_time DateTime64` and `write_time DateTime64`.
`time` is populated from collector `capture_time`, while `book_date` is the
trade/business date to which values apply. Timezone and precision are absent.
Receipt/write clocks must not be substituted for market/model as-of time.

Source `+`/`-` markers are retained as reported requiredness and are not treated
as verified physical nullability.

## Bond and FX tables

### `t_bond_price`

```text
ulid; time; book_date; market LowCardinality(String); label String
clean_price_ask/bid/mid Decimal128(12)
customized_volatility_ask/bid/mid Decimal128(12)
ev_a_spread_ask/bid/mid Decimal128(12)
ev_main_quot_ask/bid/mid Decimal128(12)
ev_price_ask/bid/mid Decimal128(12)
ev_second_quot_ask/bid/mid Decimal128(12)
ev_spread_ask/bid/mid Decimal128(12)
ev_yield_ask/bid/mid Decimal128(12)
eval_criteria String; eval_mode String
eval_volatility_ask/bid/mid Decimal128(12)
reader_write_db_time; write_time
```

Clean prices are percentages of par; `clean_price_mid` is the bid/ask mean.
Yield fields are YTM from clean prices; spread fields are Z-spreads to the MOEX
G-curve. `ev_spread_*` is described as analogous to `ev_a_spread_*`.
Customized volatilities are reportedly empty; evaluation volatilities need
clarification. `reader_write_db_time` reportedly updates every 30 minutes,
including weekends, but this is not necessarily value freshness.

### `t_forex_smile`, `t_forex_spot`, `t_forex_volatility`

```text
t_forex_smile / t_forex_spot:
  ulid, time, book_date, pair, maturity, ordinate,
  absolute_ask, absolute_bid, absolute_mid,
  ask, bid, fx_ref_spot, fxrr_ask, fxrr_bid,
  fxstr_ask, fxstr_bid, mid,
  reader_write_db_time, write_time

t_forex_volatility:
  ulid, time, book_date, pair, maturity,
  ask Decimal64(10), bid Decimal64(10), mid Decimal64(10),
  fx_alpha Decimal64(10), fx_beta Decimal64(3),
  fx_ref_spot Decimal64(7), fx_vol_spread Decimal64(3), ref_cut_off,
  reader_write_db_time, write_time
```

Smile `ordinate` is option delta (`50` for ATMF); absolute fields are
corresponding strikes and ask/bid/mid are implied volatilities. Its
`fx_ref_spot` values are explicitly reported incorrect. `t_forex_spot` repeats
many smile-shaped fields without descriptions, so it is not safe to assume
they have the same semantics. The source calls `t_forex_volatility` data
“strange” and under investigation; `fx_vol_spread` is described as reference
spot, an apparent field/description mismatch.

## Rate and inflation curve tables

### `t_rate_curve`

```text
ulid; time; book_date; currency LowCardinality(String)
label; type; generator; market; maturity; date_start; date_end
ask_convexity_spread; ask_curve_spread; ask_discount
ask_discount_basis_spread; ask_market_quote; ask_zero_coupon
ask_zero_coupon_basis_spread; ask_zero_coupon_spread
bid_convexity_spread; bid_curve_spread; bid_discount
bid_discount_basis_spread; bid_market_quote; bid_zero_coupon
bid_zero_coupon_basis_spread; bid_zero_coupon_spread
frontier_date; interval_spline_eta
mid_convexity_spread; mid_curve_spread; mid_discount
mid_discount_basis_spread; mid_market_quote; mid_zero_coupon
mid_zero_coupon_basis_spread; mid_zero_coupon_spread
selected; reader_write_db_time; write_time
```

Numeric fields above are `Decimal64(9)` and date fields are `Date32` as
reported. `type` spans inflation swaps, deposits, FRA, swaps, yields, futures,
bonds, basis swaps, swap points, FX forwards, credit indices, discount swaps
and contango. Several “discount” fields are described as probability of
correctness, which needs owner confirmation. Curve point grain, interpolation,
calibration version, quote units, selection and current-curve logic are absent.

### `t_inflation_curve`

```text
ulid; time; book_date; currency; label; type; generator; market
maturity_start; maturity_end
ask_convexity_spread; ask_cpi; ask_cpi_rate; ask_curve_spread; ask_market_quote
bid_convexity_spread; bid_cpi; bid_cpi_rate; bid_curve_spread; bid_market_quote
frontier_date; mid_convexity_spread; mid_cpi; mid_cpi_rate
mid_curve_spread; mid_market_quote; selected
reader_write_db_time; write_time
```

Numeric fields are reported as `Decimal128(17)`, including `frontier_date`,
which conflicts with its date-like name. Several spread/frontier fields are
reported unpopulated. Current documented currency/label is RUB / `RU CPI 2000`,
but this is not an invariant. `selected` means the instrument participates in
pricing; instruments may be disabled when they break interpolation.

## Volatility surfaces

### Cap/floor

```text
t_rate_cap_smile:
  ulid, time, book_date, index, type, pillar, date, ordinate,
  mid, ask, ask_cap, ask_floor, bid, bid_cap, bid_floor,
  ref_point, spread_ask, spread_bid, spread_mid, std_ask, std_bid,
  reader_write_db_time, write_time

t_rate_cap_vol:
  ulid, time, book_date, index,
  ask, ask_cap, ask_floor, bid, bid_cap, bid_floor,
  sln_shift, spread, std_ask, std_bid,
  reader_write_db_time, write_time
```

Values are `Decimal128(10)` except where otherwise reported. The source calls
`t_rate_cap_vol` apparently unnecessary and provides no business definitions;
it is not approved as a dataset solely because IDAY delivery is claimed.

### Inflation cap

```text
t_rate_inflation_cap_smile:
  ulid, time, book_date, index, payoff, pillar, ordinate,
  ask, bid, mid, spread_ask, spread_bid, spread_mid,
  reader_write_db_time, write_time

t_rate_inflation_cap_vol:
  ulid, time, book_date, index, payoff, maturity, ask, bid, mid,
  reader_write_db_time, write_time
```

Smile values are implied volatility over inflation-rate strikes. The page says
only `RU CPI 2000` and zero-coupon payoff currently. The vol table is explicitly
described as having no data, contradicting its “from 2025-11-17 IDAY” statement.

### Swaption

```text
t_rate_swaption_smile:
  ulid, time, book_date, swap_template, swap_tenor, maturity, ordinate,
  ask, bid, call_ask, call_bid, mid, put_ask, put_bid,
  spread_ask, spread_bid, spread_mid, std_ask, std_bid,
  reader_write_db_time, write_time

t_rate_swaption_vol:
  ulid, time, book_date, swap_template, swap_tenor, maturity,
  alpha, ask, beta, bid, call_ask, call_bid, mid, put_ask, put_bid,
  ref_forward, sln_shift, spread, std_ask, std_bid, weight,
  reader_write_db_time, write_time
```

Smile `ordinate` is moneyness relative to ATMF. The documented ask/bid formulas
average put and call quotes respectively, an unusual side mapping that requires
verification. Many call/put/spread/std fields are reported unused or empty.
The vol table reports multiple unpopulated SABR/vol-link/scenario fields.

### `t_gmp_hyphyp_matrices`

```text
ulid; time; book_date; gmp_type; gmp_group LowCardinality(String)
strike Int64; pillar String
value_atm; value_alpha; value_beta; value_kappa; value_rho Decimal128(10)
reader_write_db_time; write_time
```

This is described as HypHyp SABR parameter data for derivatives on the Bank of
Russia key rate and compounded RUONIA overnight rate. Strike, pillar and every
model parameter are explicitly marked for verification. Model formula/version,
units, calibration instruments and averaging method are absent.

## Verification priorities

1. Bounded metadata-only DDL for all 13 tables; do not sample model/curve values
   before owner authorization.
2. Observe coverage and row cadence separately for EOD and IDAY eras; determine
   how mode is encoded and whether dates overlap or leave gaps.
3. Establish natural/version keys, correction behavior and point-in-time-safe
   selection using `book_date` plus an authoritative source/model timestamp.
4. Record curve/surface/model names and versions, calibration instruments,
   quote units, day-count/compounding, interpolation and selected-point logic.
5. Resolve explicit quality warnings and mismatches: incorrect FX reference
   spot, strange ATM volatility, empty inflation-cap vol, `frontier_date`
   decimal type, and swaption ask/bid formulas.
6. Separate unpopulated/retired fields from zero and missing values using DDL
   defaults and bounded aggregate checks only after approval.
7. Record ownership, entitlement, retention and approved downstream research or simulation
   use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
