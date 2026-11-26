# ClickHouse database `bonds_aggregator_mc`

Status: all schemas on this page are **reported** from internal documentation;
none has been observed from ClickHouse. Inventory is schema-only because rows
contain personal, account and internal transaction data.

## Evidence and restricted-data boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2025-07-21. No database query was run. Author identities and all row
examples were intentionally omitted. Cluster placement, physical DDL, access,
ownership, population and freshness are unresolved.

Restricted fields include `trader_id`, `firm`, `account`, free-text `comment`,
internal order/trade/deal identifiers and behavior labels such as `is_trader`.
Do not store values from these fields in this repository. Row samples, exports,
identifier cardinalities and joins require explicit owner authorization,
purpose limitation, minimization/redaction and output review. Metadata-only DDL
inspection is the default safe boundary.

The source describes MOEX stock/bond trade, order and negotiated-order feeds
for internal bank accounts plus FITP YAS Calculator enrichment.

## Object index

| Object | Reported purpose |
|---|---|
| `t_trade` | internal executions from MOEX TRADES |
| `t_order` | internal orders from MOEX ORDERS |
| `t_negdeal` | internal negotiated/addressed orders from NEGDEALS |
| `t_trade_yas_calc_by_price` | YAS price-based analytics for TRADES only |

Source `+`/`-` values appear under “Not Null” and are retained as reported
requiredness. Physical nullability/defaults still require DDL verification.

## Shared market/ingestion fields

Across the three MOEX flow tables:

- `time DateTime64(6)` is package-receipt time from the exchange in MSK, not
  clearly the transaction's business event time;
- `record_id UInt64` is created by the aggregator when sending to Kafka;
- `kafka_timestamp DateTime64(6)` is Kafka receive time in MSK;
- `capture_time DateTime64(6)` is described as Kafka write time in MSK, unlike
  the “collector capture” meaning used in many other databases;
- `write_time DateTime64(6)` is ClickHouse write time in MSK.

This table-specific meaning of `capture_time` must not be normalized to other
feeds without observation.

## `t_trade`

```text
ulid FixedString(26) [+]; time DateTime64(6) [+]; record_id UInt64 [+]
short_record_id UInt64 [+]; record_class String [+]; trade_id Int64 [+]
order_id Int64 [+]; trader_id String [-]; firm String [+]; account String [+]
comment String [-]; status String [+]; securities_code String [+]
securities_type String [+]; securities_board String [-]; settle_code String [-]
ccy String [+]; ccy_deal String [+]; securities_short_name String [-]
isin String [-]; buy_sell String [-]; quantity Int64 [-]
price Decimal64(6) [-]; commision Decimal64(6) [-]
accrued_interest Decimal64(6) [+]; settlement_date Date32 [+]
kafka_timestamp DateTime64(6) [+]; capture_time DateTime64(6) [+]
write_time DateTime64(6) [+]
```

`trade_id` is the trading-system trade number; `order_id` is the originating
order number. `buy_sell`: `B` buy, `S` sell. `quantity` and accrued interest are
reported with direction-dependent sign. Do not apply an additional sign from
`buy_sell` without confirming whether values are already signed.

`price` is per security. The statement that aggregation produces VWAP requires
size weighting and a policy for signed quantities, currencies, boards and
settlement codes; a plain average is not approved. Source spelling `commision`
is retained.

## `t_order`

```text
ulid FixedString(26) [+]; time DateTime64(6) [+]; record_id UInt64 [+]
order_id UInt64 [+]; order_time String [+]; firm String [+]; account String [+]
comment String [-]; securities_code String [+]; securities_type String [+]
securities_board String [-]; settle_code String [-]; status String [+]
ccy String [+]; ccy_deal String [+]; securities_short_name String [-]
isin String [-]; buy_sell String [-]; quantity Int64 [-]; balance Int64 [+]
price Decimal64(6) [-]; accrued_interest Decimal64(6) [+]
settlement_date Date32 [+]; kafka_timestamp DateTime64(6) [+]
capture_time DateTime64(6) [+]; write_time DateTime64(6) [+]
```

The source descriptions are internally misaligned: `order_id` is called a
collector-mapping sequence and `order_time` is described as the first two class
characters. `balance` has no description. These fields are unusable as business
keys/time without owner or physical/feed verification.

Signed-quantity, VWAP, currency and accrued-interest cautions match `t_trade`.
Order status domain and lifecycle (new/change/cancel/fill) are absent.

## `t_negdeal`

```text
ulid FixedString(26) [+]; time DateTime64(6) [+]; record_id UInt64 [+]
short_record_id UInt64 [+]; record_class String [+]; deal_id UInt64 [+]
update_time DateTime64(6) [+]; firm String [+]; status String [+]
account String [+]; comment String [-]; securities_code String [+]
securities_type String [+]; securities_board String [-]; settle_code String [-]
ccy String [+]; ccy_deal String [+]; securities_short_name String [-]
isin String [-]; buy_sell String [-]; quantity Int64 [-]
repo_v_balance Decimal64(6) [-]; repo_last_v_balance Decimal64(6) [-]
balance Int64 [+]; price Decimal64(6) [-]; accrued_interest Decimal64(6) [+]
settlement_date Date32 [+]; kafka_timestamp DateTime64(6) [+]
capture_time DateTime64(6) [+]; write_time DateTime64(6) [+]
```

`deal_id` is described as a trading-system addressed-order ID.
`repo_v_balance` is current-date cash provided/borrowed for repo;
`repo_last_v_balance` is unexecuted buy-back cash balance; `balance` is
unexecuted lots.

`update_time` is last matching/cancellation change time, but if absent the
producer substitutes record timestamp. Therefore it cannot always distinguish
an actual update from fallback. Status domain, version ordering, deletions and
current-state reconstruction are unresolved.

## `t_trade_yas_calc_by_price`

```text
ulid FixedString(26) [+]; time DateTime64(6) [+]; record_id UInt [+]
trade_id Int64 [+]; isin String [-]; curve_code String [+]; num_deals Int64 [+]
value Decimal64(6) [+]; invoice_value Decimal64(6) [-]
settle_currency_name string [+]
date_usd_settle_currency_rate Decimal64(6)
settle_currency_time DateTime64(6) [-]; bond_type String [-]
is_modified Boolean [-]; is_trader Boolean [-]; is_unique Boolean [-]
price Decimal64(6) [-]; free_abs Decimal64(6) [-]; yield Decimal64(6) [-]
spread Decimal64(6) [-]; mac_duration Decimal64(6) [-]
mod_duration Decimal64(6) [-]; accrued Decimal64(6) [-]
accrued_days Decimal64(6) [-]; face Decimal64(6) [-]
total_sum Decimal64(6) [-]; remaining_sum Decimal64(6) [-]
principal Decimal64(6) [-]; dv01 Decimal64(6) [-]
write_time DateTime64(6) [+]
```

Source `UInt` is incomplete/ambiguous and lowercase `string` is preserved.
`date_usd_settle_currency_rate` is a decimal rate despite its `date_` prefix.

Reported calculation context:

- calculations apply only to the TRADES stream;
- `curve_code` identifies the spread curve, with an OFZ curve reported as
  default;
- `num_deals` counts aggregated rows;
- `value` is the calculator reference input;
- `invoice_value` is volume in units/pieces, not money;
- USD-to-settlement-currency rate comes from a Highway TRFX Spot bid/ask source;
- `settle_currency_time` is the timestamp of the FX rate used;
- `bond_type` distinguishes fixed/floating coupon;
- `is_modified` distinguishes original/modified price calculation;
- `is_trader` distinguishes human trader from robot and is restricted behavior
  metadata;
- `is_unique=1` reportedly marks a trade excluded from aggregation because RUB
  volume exceeds 50,000,000;
- outputs include price, fee sum (`free_abs` as named), yield, curve spread,
  Macaulay/modified duration, accrued interest/days, face, total/remaining/net
  principal and DV01.

The bid/ask selection rule for FX, curve version/as-of time, YAS calculator
version, calculation timestamp, yield/day-count/price conventions, aggregation
group key and meaning difference between `invoice_value` and `face` are not
captured. These outputs are not reproducible from the reported schema alone.

## Verification priorities

1. Obtain owner/security/privacy approval before any row-level query; initial
   verification is metadata-only.
2. Resolve physical types/names, especially `UInt`, `string`, `commision`, and
   misaligned `order_id`/`order_time` descriptions.
3. Establish order/trade/NEGDEALS business keys, status domains, lifecycle,
   cancellation/deletion and current-state rules.
4. Define signed quantity/accrued-interest and aggregation/VWAP semantics.
5. Record YAS version, curve snapshot, FX bid/ask selection/as-of policy,
   aggregation key and financial calculation conventions.
6. Establish event/receive/Kafka/write timestamp meanings and point-in-time
   policy without emitting restricted identifiers.
7. Record access controls, approved consumers, retention and permissible
   aggregate-only quality checks before downstream research or simulation integration.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
