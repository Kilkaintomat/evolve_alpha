# Factor `d4c3c87e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7cf4b230`; explore=`890ecd5e`; inspirations=`98a6f4be`, `af7c81a8`

## Why this mutation
This mutation preserves the liquidity-based signal structure of Parent 2 while introducing a path-quality feature (Distance to High) and residualization to address the identified weaknesses in the beta-neutral book. By replacing the noisy Parkinson normalization and binary regime filter with more robust, continuous counterparts, we expect improved signal stability and diversification.

## Insights used
- strategy_mutation[beneficial][high]: Introduce overnight versus intraday decomposition by using open/close gaps instead of simple high/low ratios; this exploits microstructure frictions missed by full-day aggregates.
- mechanism_expansion[beneficial][high]: Integrating a 'Distance to 252-day High' (TS_MAX) or drawdown-based signal could provide a distinct, non-style-correlated source of return to improve ranking.
- policy_bias_optimization[harmful][high]: The beta-neutral book (b2_net_pnl = -0.065) is losing money. The current ranking is effectively capturing market direction rather than stock-specific alpha; add residualization (REGBETA) to the intermediate signals.

## Concrete changes from the parent
1. **Replaced binary EMA-based market regime filter with a continuous tanh-transformed market trend indicator to reduce signal volatility.** — Binary switches cause sharp jumps in factor values; continuous functions allow for smoother transitions during regime shifts, preserving signal integrity.
2. **Integrated 'Distance to 252-day High' as a path-quality signal interaction.** — Adding a trend-following path-quality component helps differentiate stocks in consistent uptrends, improving non-style-correlated alpha.
3. **Added REGBETA-based residualization on the raw signal to isolate stock-specific alpha.** — The original factor showed significant market directional bias; removing beta exposure directly addresses the negative PnL in the beta-neutral book.

