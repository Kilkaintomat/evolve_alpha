# Factor `1e2c3783` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26767fd3`; explore=`f7fa82e9`; inspirations=`0195e4f0`, `86cd254a`

## Why this mutation
I integrated a microstructure-based overnight gap signal with a cross-sectional liquidity penalty to reduce style crowding and improve signal decay. The combination of overnight returns and normalized Amihud-style friction provides a more adaptive mechanism for transient alpha than pure price-based momentum.

## Insights used
- [mechanism_expansion][neutral][high]
- [liquidity_normalization][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Introduced an overnight gap component: log(open/close.shift(1)) to capture microstructure anomalies independent of intraday trends.** — Overnight price action often contains mean-reversion signals not captured by intraday momentum, effectively diversifying the source of alpha.
2. **Normalized liquidity friction using TS_RANK to prevent extreme turnover outliers.** — Replacing raw liquidity metrics with cross-sectional ranks makes the signal robust to regime shifts in market-wide ruble turnover.

