# Factor `ae12a5eb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6889b450`; explore=`b9bf96a1`; inspirations=`407b1085`, `bb63e9c3`

## Why this mutation
I am preserving the strong residual momentum core while replacing the problematic, noisy liquidity shock and static macro-regime filters with more robust, endogenous cross-sectional measures. By introducing volume-relative price momentum and using winsorized ranking for microstructure signals, I expect to improve signal-to-noise ratio and reduce style-crowding.

## Insights used
- [strategy_mutation]beneficialhigh: High turnover (47.9 annual, autocorr 0.966) indicates excessive sensitivity to intraday noise. The DECAYLINEAR(24) smoothing is too short relative to the 15-bar IC decay horizon. Increase smoothing window.
- [strategy_mutation]fragilehigh: Martin_recency is -3.35, suggesting poor drawdown consistency. The current gap_anomaly (o/c - c/o) is a classic short-term factor; add long-term structural features like dividend yield or low-volatility tilt.
- [strategy_mutation]beneficialhigh: Style_max_corr of 0.712 shows the factor is too close to canonical momentum/reversal. Introducing a non-linear interaction, like volume-weighted momentum, could reduce style crowding.

## Concrete changes from the parent
1. **Replaced the blunt Amihud liquidity shock with a rank-normalized Volume-Weighted Momentum interaction.** — The previous liquidity shock was contributing to high turnover and style-crowding. Shifting toward volume-weighted momentum creates a more endogenous and robust signal that captures price-volume interplay without the extreme outlier sensitivity of naive Amihud metrics.
2. **Increased the final DECAYLINEAR smoothing window to 45 days and added a low-volatility structural tilt.** — Expanding the smoothing window aligns the signal persistence more closely with the empirical IC decay horizon, reducing unnecessary churn. Adding a low-volatility penalty improves the drawdown profile, addressing the poor Martin-recency noted in the lineage.

