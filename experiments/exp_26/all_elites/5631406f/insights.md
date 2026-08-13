# Factor `5631406f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`487d579e`; explore=`3a45e369`; inspirations=`543d3c15`, `5200a996`

## Why this mutation
The previous momentum-based TS_RANK factor was a style clone (style_max_corr=0.925). I replaced this with an interaction between overnight gap performance and intraday microstructure volatility, using a dual-window volatility normalization and volume-price correlation to ensure structural independence from existing momentum strategies.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Introduced intraday/overnight gap interaction decomposed by microstructure volatility.** — Moving away from raw price levels to relative overnight/intraday moves targets unique microstructure anomalies, increasing potential for uncorrelated alpha and reducing style correlation.
2. **Implemented volatility-normalized volume-price trend conviction scores.** — Normalizing by range-based volatility dampens signal noise in unstable regimes, improving Martin-recency by keeping the book out of high-volatility, low-alpha periods.

