# ClickHouse database `spider`

Status: both schemas are **reported** from internal documentation; neither has
been observed from ClickHouse.

## Evidence and use boundary

The user supplied the documentation on 2026-09-08; the source page was last
edited 2026-05-07. No database or website query was run. Document-author
identities, broker/source names, URLs and row values were intentionally omitted.
Physical DDL, upstream mappings, collection rules, cluster placement, access,
ownership, engines, keys, coverage, freshness, retention and approved consumers
remain unresolved.

Broker-attributed quotes and internal producer metadata may be commercially or
operationally sensitive. Public website parsing does not itself establish
licensing or redistribution rights. This catalog is schema-only and does not
authorize value sampling, source crawling, export or trading use.

## Object index

| Table | Reported purpose |
|---|---|
| `t_broker_price` | broker bond/OFZ quotes |
| `t_crypto_currency_rate` | cryptocurrency rates parsed from public sources |

## `t_broker_price`

```text
ulid FixedString(26) [+]
time DateTime64(6, 'Europe/Moscow') [+]
ofz String [+]
ticker String [+]
side String [+]                        -- reported domain: ASK, BID
price Decimal(18,6)                    -- no source requiredness marker
lp String [+]
isin String [+]
capture_time FixedString(26) [+]
sending_time FixedString(26) [+]
write_time FixedString(26) [+]
```

`time` is the timestamp contained in the website message (source label `zzz`).
`ofz` is described as the numeric part of the ticker after removing the `OFZ-`
prefix, but its physical type is `String`. `lp` identifies the broker/liquidity
provider that supplied the quote. Broker and quote values remain outside
value-level inventory.

Although `capture_time`, `sending_time` and `write_time` are described as
collector processing, scraper-to-Kafka message formation, and ClickHouse write
times in MSK, all three are reported as `FixedString(26)`. Their lexical format,
parseability, precision, timezone suffix, default/sentinel behavior and ordering
properties require physical verification.

## `t_crypto_currency_rate`

```text
ulid FixedString(26) [+]
time DateTime64(6, 'Europe/Moscow') [+]
symbol String [+]
source String [+]
price Decimal(18,6) [-]
service_producer String [+]
kafka_time DateTime64(6, 'Europe/Moscow') [+]
write_time DateTime64(6, 'Europe/Moscow') [+]
```

`time` is the website-message timestamp (source label `zzz`). `source` names
the source website and refers to a URL mapping on another internal documentation
page that was not supplied or accessed. `service_producer` names the parsing
component. No source or producer values are retained here.

## Contract cautions

- Source `+`/`-`/blank markers are reported requiredness, not verified physical
  nullability.
- Neither table documents stable source message IDs, scrape-run IDs, corrections,
  deletions, duplicate/republication behavior or `ulid` generation.
- Broker quotes lack quote status/firmness, size, validity window, settlement,
  currency, yield, accrued-interest/clean-dirty convention and executable venue.
- The relationship and consistency rules among `ofz`, `ticker` and `isin` are
  unknown; `ofz` extraction may fail for nonconforming instruments.
- Crypto `symbol` lacks base/quote orientation, asset/network namespace and
  quote currency; `price` cannot be compared across sources as documented.
- Website-message time, collector/scraper time, Kafka time and database write
  time have different meanings and no established causal-order guarantee.
- Referenced upstream URL mapping and public-feed contract were not provided;
  source lineage remains incomplete.

## Verification priorities

1. Metadata-only DDL for exact timestamp/string types, nullability, engines,
   keys, partitions, TTL and distributed/local topology.
2. Verify the three `FixedString(26)` timestamp fields, their serialized format
   and safe parsing rules before temporal use.
3. Establish canonical source mappings and collection/license lineage without
   persisting URL or broker values in this repository.
4. Define business grain, duplicate/revision rules, source identifiers and
   point-in-time-safe event/receipt/write selection.
5. Define broker quote conventions and crypto symbol/price currency/network
   semantics before comparison or research use.
6. Record coverage, freshness, retention, accountable owner and approved
   aggregate use before dataset promotion.

The governing workflow is
[Source inventory](../../references/knowledge-intake.md).
