# Factor `d8a795f6` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`55e4bfdf`; explore=`ea34bd0e`; inspirations=`c1e1f625`, `216a4d6e`

## Why this mutation
I am combining the structure of the high-fitness price-volume correlation mechanism with an adaptive turnover-regularized smoothing approach. By replacing raw rank-based volume with an 'abnormal volume' shock and introducing a cross-sectional ZSCORE, I aim to improve directionality and reduce the high turnover penalty observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]: The factor exhibits high turnover (145.8) leading to a significant penalty. Increase the windows (e.g., to 20-40) or add DECAYLINEAR to smooth signals and lower turnover, improving fitness.
- [strategy_mutation][beneficial][high]: Negative b2_net_pnl suggests the alpha is noisy. Replace the raw volume rank with 'abnormal volume' (volume / EMA(volume, 60)) to capture institutional flow shocks rather than just size ranking.
- [policy_bias][harmful][high]: RankIC is low (0.0025). The signal currently lacks strong cross-sectional directionality. Add a cross-sectional RANK or ZSCORE to the final output to enforce better dispersion across the 50-stock universe.

## Concrete changes from the parent
1. **Replaced the raw volume rank mechanism with a localized 'abnormal volume' shock derived from the ratio of volume to its 60-day EMA.** — Institutional volume shocks often precede significant price moves; by normalizing current volume against a long-term moving average, we capture 'abnormal' flow rather than noise, which should improve the signal's information content (RankIC).
2. **Introduced a cross-sectional ZSCORE to the final output signal and increased the correlation lookback window.** — The ZSCORE ensures the factor maintains a standard cross-sectional dispersion, addressing low RankIC and improving the signal's ability to rank names effectively across the 50-stock universe.
3. **Increased the smoothing lookback from 6 to 20 bars and applied DECAYLINEAR for signal stabilization.** — High turnover is the primary fitness killer. Increasing the smoothing horizon reduces the sensitivity to daily noise, thereby decreasing trading frequency and turnover costs.

