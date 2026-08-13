# Factor `f0c98ef8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`15279d1a`; explore=`33ce39df`; inspirations=`50543880`, `d494d245`

## Why this mutation
I am replacing the noisy macro-trend and high-turnover EMA approach with a VWAP-divergence mechanism and a volatility-adjusted momentum signal. This preserves the structural depth of the parent while addressing the identified weaknesses of noise sensitivity and style overlap.

## Insights used
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][fragile][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced the USDRUB macro-trend with a VWAP-to-close deviation signal.** — VWAP-to-close divergence is a robust microstructure indicator of intraday pressure, providing cleaner signal information than the noisy USDRUB macro-regime filter.
2. **Implemented volatility-adjustment for momentum using a rolling standard deviation.** — Scaling momentum by trailing volatility (TS_STD) stabilizes the signal during high-volatility regimes, directly addressing the Martin_recency instability issues.

