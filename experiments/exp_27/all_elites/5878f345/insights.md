# Factor `5878f345` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`188b8969`; explore=`7a37c840`; inspirations=`64e2198e`, `e9adc88b`

## Why this mutation
The current model suffers from slow signal decay and excessive turnover, dragging down the Martin ratio. I am introducing a regime-dependent liquidity filter using Amihud-style impact (abs(ret)/value) and dynamic scaling to prioritize signal quality during low-volatility regimes.

## Insights used
- [strategy_mutation] (beneficial) (high): Liquidity filter (1.0 / turnover) is currently applied as a rank. Replace with an Amihud-style impact measure: use the ratio of (abs(ret) / value) to better capture intraday liquidity friction.
- [strategy_mutation] (harmful) (high): High factor_autocorr_raw (0.964) and signal_turnover_ann (39.9) indicate excessive smoothing. Reduce DECAYLINEAR(..., 60) to 20-30 bars to increase signal responsiveness and capture sharper returns.
- [policy_bias] (fragile) (medium): The signal dominates in high-volatility regimes due to TS_STD scaling. Introduce a regime-dependent filter using the ratio of short-term vs long-term TS_STD to dampen signals during vol-shocks.

## Concrete changes from the parent
1. **Implemented Amihud-style liquidity impact measure using (abs(ret) / value).** — Replacing simple inverse turnover with an impact measure better discriminates between liquid institutional volume and erratic retail activity, improving signal robustness.
2. **Reduced DECAYLINEAR smoothing window from 60 to 25 bars.** — Lowering the decay window makes the signal more responsive to recent microstructure anomalies, directly addressing the excessive smoothing identified in the parent metrics.
3. **Introduced a volatility regime-switch filter based on TS_STD ratio.** — Scaling by the ratio of short-to-long term volatility dampens signal intensity during structural breaks or volatility shocks, protecting the beta-neutral book from noise-induced drawdowns.

