# Factor `ba8ab848` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a39b3294`; explore=`47908c30`; inspirations=`eaff599d`, `09e4f087`

## Why this mutation
I am replacing the unstable USDRUB regime-switching mechanism and the high-churn DECAYLINEAR(5) with a more robust cross-sectional filter that uses rolling 20-day Amihud liquidity and a 5-day mean reversion component. By smoothing the liquidity penalty and lengthening the decay window, we aim to reduce the signal turnover and improve the RankIC while maintaining the microstructure focus.

## Insights used
- [strategy_mutation][beneficial][medium]: Amihud liquidity (ret.abs() / value) is highly volatile. Use TS_MEAN(amihud, 20) to smooth the liquidity penalty, reducing the turnover (currently 82.0) without losing its signal quality.
- [strategy_mutation][beneficial][medium]: The overnight gap signal (o/c.shift(1)-1) generates high churn. Replace it with a 5-day mean-reversion component to better align with the 3-day holding period implicit in the T+2 fitness.
- [strategy_mutation][rigid][low]: The factor currently uses DECAYLINEAR(5) on a noisy aggregate. Increase the decay window or use a median-based smoothing to improve the rank autocorrelation (currently 0.896) towards the target zone.

## Concrete changes from the parent
1. **Replaced the volatile USDRUB regime-switching multiplier and overnight gap signal with a stable 5-day mean reversion component; specifically used (c / c.shift(5) - 1.0) with an inverted sign.** — The previous signal was overly sensitive to noisy regime conditions, causing high churn. A standard mean-reversion component provides a more consistent, structural source of alpha aligned with the T+2 horizon.
2. **Smoothed the Amihud liquidity penalty using a 20-bar rolling mean; replaced raw Amihud with TS_MEAN(rank_illiquidity, 20).** — Raw liquidity metrics are prone to spikes that cause unnecessary turnover. Smoothing with a rolling window preserves the structural liquidity signal while dampening noise-driven trades.
3. **Increased the final signal decay window from 5 to 20 bars; implemented using DECAYLINEAR to target a higher rank autocorrelation regime.** — The previous 5-bar window was too short for the alpha decay, leading to excessive turnover. Increasing the window to 20 aligns the decay with the signal's persistence, reducing costs and volatility.

