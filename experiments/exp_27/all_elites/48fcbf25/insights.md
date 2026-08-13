# Factor `48fcbf25` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`988e53aa`; explore=`15e350a9`; inspirations=`d7fb19ef`, `1663a350`

## Why this mutation
The previous price-pressure signal was ineffective and style-correlated. I replaced it with a robust microstructure-based anomaly combining Corwin-Schultz spread estimation and macro-regime conditioning (USDRUB trend), which targets idiosyncratic performance without relying on stale momentum.

## Insights used
- [strategy_mutation][harmful][high]: Current price pressure signal has near-zero RankIC (0.0006) and poor recency RankICIR (-1.255). The reversal/pressure logic is ineffective; replace price-shadows with Amihud liquidity or Corwin-Schultz spread-based microstructure anomalies.
- [strategy_mutation][neutral][high]: The factor shows zero market-residual skill. Incorporate macro-regime conditioning by multiplying the signal by the sign of the recent 20-bar change in USDRUB or Brent to capture trend-following behavior.
- [strategy_mutation][beneficial][medium]: Factor decay is too fast (1.2 bars). Introduce a multi-scale decay mechanism (e.g., blend of 5-bar and 60-bar EMAs) to capture both short-term mean reversion and medium-term trend persistence.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz-inspired liquidity proxy using High/Low price range ratios to identify assets with unusual intraday spreads.** — This replaces the ineffective price-shadow signal with a standard microstructure anomaly that captures market-making friction, which is more predictive of short-term idiosyncratic movemenets.
2. **Added macro-regime conditioning by multiplying the signal with the sign of the 20-bar USDRUB change.** — Conditioning the idiosyncratic signal on the macro environment helps filter out noise and captures trend-following alpha in regimes where the currency dominates market sentiment.
3. **Introduced a multi-scale smoothing mechanism using a blend of 5-bar and 60-bar EMAs.** — This stabilizes the signal across different time horizons, addressing the extremely low ic_decay_horizon_raw (1.2 bars) and ensuring the factor remains predictive over medium-term periods.

