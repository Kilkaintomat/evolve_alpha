# ClickHouse database `cbr`

Status: all six schemas are **reported** from internal documentation; none has
been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-07; the source page was last
edited 2026-05-07. No database or website query was run. Document-author
identities and row values were intentionally omitted. Physical DDL, source
URLs, collection logic, cluster placement, access, ownership, engines, keys,
coverage, freshness, retention and approved consumers remain unresolved.

The page describes data collected from a website by an internal scraper called
“Паук” in the source. Apparent public provenance does not itself establish the
exact source publication, licensing, transformation fidelity or research and
simulation rights for these ClickHouse copies.

## Object index

| Table | Reported purpose |
|---|---|
| `t_swap_sell_terms` | terms for FX swaps selling foreign currency for rubles |
| `t_swap_sell_volume` | volumes of those FX-swap operations |
| `t_averaging_periods` | reserve-averaging and regulation schedules |
| `t_required_reserves` | required reserves of credit institutions |
| `t_factors_liquidity` | factors forming banking-sector liquidity |
| `t_mandatory_reserve` | mandatory-reserve ratios; object name conflicts with the schema label |

## Shared ingestion fields

Every reported table contains:

```text
ulid FixedString(26) [+]
time DateTime64 [+]
kafka_time DateTime64 [+]
write_time DateTime64 [+]
```

`time` is scraper receipt time from the website, `kafka_time` is Kafka write
time in MSK and `write_time` is ClickHouse write time in MSK. The page shows
microsecond-formatted Kafka/ClickHouse values but does not declare timestamp
precision or timezone in the physical type. Publication, source update,
effective-as-of and revision timestamps are absent.

## Reported schemas

### `t_swap_sell_terms`

```text
currency String [+]
settlements DateTime64 [+]
trade_date DateTime32 [+]
fc_sell_date DateTime32 [+]
rub_sell_date DateTime32 [+]
rub_interest_rate Decimal64(6) [+]     -- percent per annum
fc_interest_rate Decimal64(6) [+]      -- percent per annum
base_swap_rate Decimal64(6) [+]        -- rubles per foreign-currency unit
swap_points Decimal64(6) [+]           -- rubles
max_size Decimal64(6) [+]              -- billion foreign-currency units
```

The exact meaning of `settlements` relative to the three dated fields is not
defined. Currency code standard, tenor convention, day count and sign/rounding
rules are absent.

### `t_swap_sell_volume`

```text
currency String [+]
settlements String [+]
trade_date DateTime32 [+]
volume_fc Decimal64(6) [+]              -- million foreign-currency units
volume_rub Decimal64(6) [+]             -- million rubles
```

Unlike `t_swap_sell_terms`, `settlements` is a `String`. No join key or
canonical mapping between the two settlement representations is documented.

### `t_averaging_periods`

```text
start_period DateTime32 [+]
end_period DateTime32 [+]
length_period Int8 [+]                 -- days
calculation_period DateTime32 [+]
start_reg_period DateTime32 [+]
end_reg_period DateTime32 [+]
```

The source describes reserve averaging for a corresponding reporting period.
It does not define whether endpoints are inclusive, how `calculation_period`
encodes a period in one timestamp, or whether `length_period` is calendar or
business days. `Int8` caps the positive duration at 127 unless negative values
have a special meaning.

### `t_required_reserves`

```text
averaging_period DateTime32 [+]        -- first day of averaging period
avg_actual_daily Decimal64(6) [-]
avg_required_reserves Decimal64(6) [+]
special_required_reserves Decimal64(6) [+]
```

Units, reporting population, consolidation scope, missing-value semantics and
restatement rules are not documented. The `-` marker on `avg_actual_daily` is
reported notation, not verified nullability.

### `t_factors_liquidity`

```text
date DateTime32 [+]
change_in_cash Decimal64(6) [+]
change_in_general Decimal64(6) [+]
change_in_general_ofz Decimal64(6) [+]
change_in_general_deposits Decimal64(6) [+]
change_in_general_repo Decimal64(6) [+]
fx_market Decimal64(6) [+]
operation_fx_market Decimal64(6) [+]
operation_liquidity Decimal64(6) [+]
```

The measures describe changes in cash, expanded-government accounts and debt,
Federal Treasury deposits/repo, Ministry of Finance and Bank of Russia FX
operations, and Bank of Russia liquidity provision/absorption. Units, sign
conventions, frequency, component/total relationships and revision policy are
absent.

### Reported `t_mandatory_reserve`

The section title names `cbr.t_mandatory_reserve`, but the schema header beneath
it repeats `cbr.t_factors_liquidity`. The intended physical object is therefore
**unresolved**. The reported object-specific fields are:

```text
non_resident_normative Decimal64(6) [+]
upd_id Int32 [+]                       -- Highway update code
```

The measure is described as the mandatory-reserve ratio for universally
licensed banks' liabilities to non-resident legal entities denominated in the
currency of the Russian Federation. No effective date, end date, other
institution/liability/currency categories or unit convention is documented.
`upd_id` has no namespace, ordering or reset contract.

## Contract cautions

- Source `+`/`-` markers are reported requiredness and do not establish
  physical nullability.
- Calendar-like fields use `DateTime32` rather than `Date`; timezone and
  normalization-to-midnight behavior require verification.
- Scraper receipt time cannot substitute for publication or effective time in
  point-in-time research; website revisions could arrive under a later receipt
  timestamp with no source version identifier.
- `ulid` is described only as an entity ID; its generation point, stability
  across scraper reruns and relationship to business keys are unknown.
- No deletion, correction, provenance URL/page ID, source checksum or scrape
  run ID is documented.
- Monetary/unit scales differ across tables: `max_size` is billions while swap
  volumes are millions; factor and reserve units are unspecified.

## Verification priorities

1. Metadata-only `DESCRIBE`/`SHOW CREATE` for exact object names, timestamp
   types, nullability, engines, keys, partitions, TTL and topology.
2. Resolve `t_mandatory_reserve` versus repeated `t_factors_liquidity`, and the
   `settlements` type/domain mismatch between swap terms and volumes.
3. Identify canonical CBR source pages/files, publication calendar, scraper
   transformations, revision behavior and stable business keys.
4. Establish effective/publication/receipt/write clock semantics and a
   point-in-time-safe revision rule.
5. Define units, signs, day-count/tenor conventions, period boundaries and
   component reconciliation.
6. Record coverage, freshness, retention, owner and approved research or
   simulation use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
