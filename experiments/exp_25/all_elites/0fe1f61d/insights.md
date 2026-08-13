# Factor `0fe1f61d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9024d363`; explore=`5eafd652`; inspirations=`3c1dc68e`, `c796c1b7`

## Why this mutation
The current model uses high-latency EMA smoothing which contributes to excessive turnover. I am introducing a dual-decay mechanism (fast and slow signals) to balance responsiveness with persistence, while integrating a volatility-scaled microstructure pressure factor to improve the risk-adjusted return.

## Insights used
- High factor_autocorr_raw (0.969) indicates extreme persistence, but signal_turnover_ann (39.9) is excessive. Shift from wide-window EMA smoothing to a shorter decay or non-linear weight to reduce churn.
- Intraday pressure (c - vwap) is currently linear-ish after SIGNEDPOWER. Explore using low-minus-high volatility (Parkinson range) as a conditioning factor to scale the signal by intraday range risk.

## Concrete changes from the parent
1. **Implemented a dual-decay alpha structure by blending fast (20-day) and slow (120-day) decay linear components.** — This allows the factor to capture immediate liquidity shocks (fast) while maintaining structural trend persistence (slow), reducing reliance on a single fixed-window EMA that was generating high turnover.
2. **Conditioned price pressure using the 20-day Parkinson range (High-Low) instead of simple ZSCORE.** — Normalizing by the intraday range ensures that microstructure pressure is scaled by the stock's own volatility, preventing high-volatility names from disproportionately dominating the cross-section.

