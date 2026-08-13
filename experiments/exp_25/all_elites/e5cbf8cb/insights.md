# Factor `e5cbf8cb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e4b30e2a`; explore=`baf48999`; inspirations=`8253c0c7`, `9c2184e4`

## Why this mutation
I am introducing a liquidity-conditioned volume-price interplay mechanism to replace the noisy volatility-momentum signal. By using the ratio of volume to turnover (a proxy for relative liquidity intensity) coupled with a 20-day trend-decay, I aim to reduce signal noise and improve rank IC whilst maintaining a reasonable turnover profile.

## Insights used
- [mechanism_design][harmful][high]: The current factor uses a volatile squared-transformation of price-volatility. The high autocorrelation (0.95) and poor fitness suggest the mechanism captures noise rather than alpha. Replace with liquidity-conditioned volume-price interplay.
- [feature_engineering][beneficial][medium]: Current fitness is dragged down by shallow signal edge despite positive net_pnl. Incorporate macro-conditioned tilts (e.g., USDRUB sensitivity) to provide structural diversification beyond generic volatility-based momentum.
- [strategy_mutation][beneficial][medium]: The factor shows a style_max_corr of 0.45, suggesting it is not fully overlapping with canonical styles. Focus on exploiting this niche by adding liquidity-beta components (e.g., Amihud liquidity shocks) to differentiate further.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned momentum signal that scales price returns by the ratio of daily turnover to a 60-day moving average.** — This replaces the noisy price-volatility metric with a volume-informed trend measure, which should capture microstructure frictions and improve signal signal-to-noise ratio, aligning with the goal of moving away from pure volatility-based signals.
2. **Integrated a macro-tilt factor using the USDRUB exchange rate trend, normalized cross-sectionally.** — Adding a macro-sensitive component diversifies the signal source beyond stock-specific price action, which helps to improve fitness by capturing regime-specific alpha and reducing reliance on purely endogenous indicators.

