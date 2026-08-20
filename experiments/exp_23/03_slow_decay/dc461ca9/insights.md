# Factor `dc461ca9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ff58441d`; explore=`f145e0c5`; inspirations=`e6e8cf89`, `c91978df`

## Why this mutation
The factor currently suffers from high signal turnover due to the 30-bar DECAYLINEAR window, hurting fitness through the turnover regularizer. By increasing this window to 90 bars and introducing a regime-dependent scaling factor using USDRUB volatility, I aim to stabilize the signal and improve drawdown consistency (Martin ratio).

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies heavily on Amihud liquidity and Parkinson range. While valid, it correlates strongly (0.896) with existing styles. Transition to cross-sectional lead-lag macro interactions to reduce style correlation.
- [threshold_tuning][fragile][medium]: The signal_turnover_ann (59.0) is too high, leading to excessive turnover costs. Increase the DECAYLINEAR window from 30 to 60-90 to stabilize rank autocorrelation and lower costs.
- [strategy_mutation][fragile][high]: Martin_recency is -1.712, indicating poor consistency across time blocks. Add a regime-switching logic using USDRUB or Brent trends to condition the momentum signal's sensitivity.

## Concrete changes from the parent
1. **Extended the signal smoothing horizon from 30 bars to 90 bars.** — This increases signal persistence and reduces daily churn, effectively lowering the turnover regularizer cost which is currently dragging down the overall fitness.
2. **Introduced a regime-dependent volatility scaling factor based on USDRUB.** — By scaling the signal strength against recent FX volatility, we dampen exposure during unstable macro regimes, which should improve the Martin recency ratio and signal consistency.

