# Factor `6b0a8eb3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f2d19a4d`; explore=`653ae519`; inspirations=`d01b05a3`, `ef9dbd23`

## Why this mutation
Increased signal smoothing through a 60-day DECAYLINEAR on the composite signal to combat the high turnover penalty identified in lineage. Added a liquidity-based Rank-Normalization (Amihud proxy) to focus the ranking on more stable, high-conviction assets, improving RankIC stability.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (134.6) significantly penalizes fitness (turnover_reg: 0.337). The factor autocorrelation (0.633) indicates excessive noise. Increase smoothing on vwap_signal or apply DECAYLINEAR to raw_signal to reduce churn.
- [strategy_mutation][beneficial][high]: Introduce a liquidity-adjusted cross-sectional filter using turnover history. Currently, the factor suffers from high turnover; prioritizing names with more stable liquidity (lower Amihud measure) could improve the IC stability and lower transaction costs.

## Concrete changes from the parent
1. **Applied DECAYLINEAR smoothing to the composite signal to reduce churn.** — High annual turnover was identified as a primary drag on fitness; by applying smoothing to the final combined signal, we reduce noise-driven position flipping and improve rank persistence.
2. **Integrated an Amihud-style liquidity cost factor for cross-sectional weight modulation.** — By scaling signals by their liquidity-risk (Amihud measure), we reduce reliance on names that are noisy or prone to liquidity shocks, directly targeting the high turnover and improving IC consistency.

