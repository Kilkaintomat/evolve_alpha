# Factor `658445df` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5674f80f`; explore=`e1cb71b4`; inspirations=`82651b54`, `526c8d38`

## Why this mutation
I am combining the high-conviction Corwin-Schultz microstructure friction signal with a sharper regime filter and a volatility-of-volatility dampener. This reduces signal noise during market transitions and addresses the turnover/MDD issues identified in the lineage.

## Insights used
- Turnover is currently 46.0, triggering a 0.115 penalty. Increasing DECAYLINEAR windows beyond 504 or applying stronger EMA smoothing will lower rank autocorrelation, reducing trading costs and regularizer impact.
- Corwin-Schultz effectively captures liquidity-driven cost pressure. Add an Amihud illiquidity interaction term to further refine the 'liquidity_factor' signal and improve the cross-sectional ranking quality.
- The final_signal uses raw 60-day volatility for normalization. This can be unstable during market stress. Use a volatility-of-volatility (vol-of-vol) cap or rank-based normalization to prevent signal explosive behavior.

## Concrete changes from the parent
1. **Increased signal smoothing by extending DECAYLINEAR windows to 252 and 504, creating a lower-turnover, more persistent factor.** — High churn directly eats into fitness through the turnover regularizer. Longer horizons align the signal with the fitness recency weight and improve signal-to-noise ratio.
2. **Integrated an Amihud-style illiquidity interaction term into the liquidity factor.** — Interacting the bid-ask proxy with turnover filters out retail noise, ensuring the signal prioritizes assets where cost pressure is most institutionally significant.
3. **Added a volatility-of-volatility (vol-of-vol) dampener to the final normalization process.** — Standard volatility normalization can fail during regime shifts. Dampening based on the stability of volatility prevents the strategy from scaling into assets experiencing unstable, regime-breaking price action.

