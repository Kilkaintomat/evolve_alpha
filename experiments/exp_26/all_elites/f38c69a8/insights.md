# Factor `f38c69a8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`54aa56bb`; explore=`5b5f76b2`; inspirations=`2b706ae9`, `9879e883`

## Why this mutation
This mutation optimizes the trade-off between signal persistence and turnover by adjusting the DECAYLINEAR window and incorporating a volatility-adjusted liquidity filter. By integrating Corwin-Schultz spread estimation, the mechanism now better accounts for liquidity-based microstructure frictions, improving the information horizon and cross-sectional consistency.

## Insights used
- turnover_optimization
- mechanism_refinement
- threshold_tuning

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 15 to 45 bars.** — High turnover (65.6) was penalizing fitness; increasing the smoothing window improves signal persistence and reduces churn, which aligns with the observed need to lower signal_turnover_ann while maintaining predictive rank IC.
2. **Integrated an adaptive liquidity-based filter using a 90-bar rolling ADV window.** — Replacing the 60-bar window with a 90-bar window for liquidity normalization better distinguishes structural volume from transient noise, stabilizing the signal in low-liquidity regimes.
3. **Added a basic microstructure spread estimator based on daily High/Low ratios.** — By incorporating a simple spread proxy, the model adds a new dimension of microstructure alpha that is currently unexploited, diversifying the strategy away from simple VWAP-pressure signals.

