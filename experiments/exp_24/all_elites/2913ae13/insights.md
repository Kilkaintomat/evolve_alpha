# Factor `2913ae13` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6a9c5f3`; explore=`0aadd7cf`; inspirations=`921a1e7b`, `f03ae666`

## Why this mutation
The program suffers from high turnover and poor beta-neutral performance. I will reduce signal volatility by applying volatility normalization to individual components before synthesis and introduce a macro-trend tilt to stabilize performance across regimes.

## Insights used
- The factor relies on reversion and illiquidity, showing high style correlation (0.814). To reduce style crowding, replace the static Parkinson volatility denominator with a forward-looking or regime-aware volume-price flow indicator.
- Factor signal_turnover_ann is 33.3, significantly higher than the 10x threshold for slow rankings. Increase the DECAYLINEAR window or apply a stronger smoothing function to reduce turnover and meet the turnover penalty.
- Introduce a macro-factor conditional tilt using USDRUB / Brent trends to replace the current simplistic regime_mask, leveraging the market context available in input fields.

## Concrete changes from the parent
1. **Component-wise volatility normalization; pre-calculating ZSCORE and scaling intermediate signals before final integration.** — This stabilizes the signal ranking by ensuring no single, high-volatility component dominates the cross-section, which was previously causing excessive turnover and style crowding.
2. **Macro-conditioned regime filter; replacing a simple market-trend mask with a multi-factor trend signal using USDRUB and IMOEX momentum.** — Adding macro context like USDRUB helps adapt to structural market shifts, which improves the Martin ratio and reduces sensitivity to isolated equity-only regime flips.
3. **Increased signal smoothing; switching from a single-window DECAYLINEAR(252) to a multi-stage smoothing approach with 378-day decay.** — This reduces the high signal turnover (33.3) by damping fast-moving noise while maintaining long-term alpha persistence, directly addressing the turnover penalty.

