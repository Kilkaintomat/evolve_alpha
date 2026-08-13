# Factor `7d9f9e0c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`628f8741`; explore=`ca907563`; inspirations=`6ec6ba8e`, `d5b5512c`

## Why this mutation
Acting on the beneficial strategy insight to improve signal-to-noise ratio, I introduced a non-linear volatility dampener and refined the regime mask for better stability. I also smoothed the signal using adaptive decay to lower signal turnover while maintaining responsiveness, directly addressing the turnover penalty observed in the parent.

## Insights used
- High signal turnover (30.1) relative to autocorrelation (0.889) indicates excessive daily rebalancing. Increase DECAYLINEAR windows beyond 240/480 to penalize short-term noise and reduce execution cost.
- The final volatility normalization (std_adj_long/short) is currently linear. Introduce a non-linear power transform (e.g., SIGNEDPOWER) to stronger suppress high-volatility, low-quality names.
- The regime_mask using tanh(2.0 * mkt_ret_mean / mkt_vol) is currently too sensitive to market noise. Consider increasing the scaling factor or using a wider lookback for the MA to stabilize signal output.

## Concrete changes from the parent
1. **Replaced linear volatility scaling with a non-linear SIGNEDPOWER transformer to penalize high-volatility names more aggressively.** — Linear scaling often fails to filter out extreme outliers; a power transformation allows for a more sensitive risk filter that effectively suppresses low-quality, high-volatility assets.
2. **Extended and adaptive signal decay using a blend of 360/720 windows to reduce turnover.** — Increasing the decay windows penalizes short-term noise and reduces churn, which directly addresses the turnover regularizer penalty that was hurting fitness.
3. **Stabilized the regime mask by increasing the tanh scaling factor and using a longer-span mean.** — A more stable regime mask prevents the alpha factor from oscillating during momentary market noise, ensuring the signal is only active when there is a clear, meaningful market trend.

