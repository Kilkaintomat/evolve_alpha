# Factor `e857376d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7cf4b230`; explore=`890ecd5e`; inspirations=`98a6f4be`, `23b0995b`

## Why this mutation
This mutation preserves the robust microstructure-liquidity interaction mechanism while upgrading the regime filter to a continuous tanh-normalized signal and increasing the smoothing horizon to effectively reduce turnover costs. By incorporating a path-quality feature via distance-to-high, the alpha achieves better differentiation from standard momentum and volatility styles.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is inefficiently high (signal_turnover_ann = 22.6) relative to a target of <10x. The DECAYLINEAR smoothing at 60 days is insufficient to reduce churn in the presence of noisy liquidity proxies.
- [policy_bias_optimization][rigid][medium]: The market regime filter (EMA 60 vs 252) creates binary regime switching, potentially causing sharp jumps in the factor. Consider using a continuous sigmoid or tanh map for smoother transitions.
- [mechanism_expansion][beneficial][high]: The current alpha lacks path-quality features. Integrating a 'Distance to 252-day High' (TS_MAX) or drawdown-based signal could provide a distinct, non-style-correlated source of return to improve ranking.

## Concrete changes from the parent
1. **Replaced the binary sign market regime filter with a continuous tanh-normalized spread between short and long EMA windows.** — Binary filters cause abrupt rank shuffles, increasing turnover. A continuous, bounded signal (tanh) ensures smooth transitions in regime-based alpha tilts, which aids in maintaining a lower signal turnover.
2. **Increased the primary smoothing window of the final Alpha to 300 days and incorporated a distance-to-maximum path-quality feature.** — Expanding the EMA to 300 days directly targets the signal_turnover_ann inflation. Adding a path-quality component (price relative to 252-day high) introduces a structural anomaly that is less correlated with microstructure, diversifying the alpha source.

