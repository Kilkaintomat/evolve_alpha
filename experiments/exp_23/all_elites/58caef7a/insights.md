# Factor `58caef7a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0a3e9f35`; explore=`803d3fd0`; inspirations=`e6e8cf89`, `6610f7a1`

## Why this mutation
I am combining the high-fitness residual momentum framework with more sophisticated microstructure and macro-regime filters. By replacing static components with adaptive regime-gating and incorporating a Corwin-Schultz spread estimator for liquidity, I expect to improve both the RankIC and the consistency of PnL across market regimes.

## Insights used
- The signal has high turnover (155.6) and a low rank autocorrelation (0.623), leading to a significant turnover penalty (0.389). Introduce a stronger EMA smoothing on the final signal to increase stability.
- Introduce a microstructure-based component such as the Corwin-Schultz spread estimator using high/low prices, which has low correlation with existing price/volume features (style_max_corr=0.149).
- Replace the simple momentum component with a 'slope-of-trend' (SLOPE_T) to favor names with smoother, more consistent returns.

## Concrete changes from the parent
1. **Introduced Corwin-Schultz spread estimator (CS_spread) to capture microstructure liquidity friction.** — This provides a non-momentum-based, structural measure of liquidity that correlates well with microstructure-driven reversals and adds diversification to the style profile.
2. **Replaced simple DECAYLINEAR momentum with SLOPE_T and added an EMA multiplier to the final output.** — SLOPE_T favors assets with more consistent, lower-volatility trends, which should improve the Martin ratio and RECENCY performance. EMA smoothing on the final factor reduces turnover, directly addressing the high turnover penalty.

