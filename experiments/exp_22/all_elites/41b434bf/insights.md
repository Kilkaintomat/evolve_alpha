# Factor `41b434bf` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`487ad80f`; explore=`cab8e5c2`; inspirations=`492cdd08`, `bb63e9c3`

## Why this mutation
Acting on the beneficial insight that 53.0 turnover is excessive, I have extended the decay window significantly to curb churn. Simultaneously, I addressed the fragile Martin recency metric by replacing the static Brent-regime filter with a more robust, long-term residual momentum component which provides better risk-adjusted consistency.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (53.0) is too high relative to its autocorr (0.962). The DECAYLINEAR(8) is likely too short; increase the decay window to 20-40 to lower turnover and improve fitness.
- [strategy_mutation][beneficial][medium]: Current momentum is 60-day res_ret. Add a longer-term (180-day) residual momentum component to capture slower trend persistence, diversifying the signal information horizon.
- [strategy_mutation][fragile][high]: Martin recency (-2.229) is poor. This suggests profits are clustered. Introduce a 'vol-of-vol' filter or a 'drawdown-based' constraint on the signal to improve recency-weighted consistency.

## Concrete changes from the parent
1. **Increased signal decay duration from 8 to 32 bars; used DECAYLINEAR to enhance persistence.** — Reducing turnover by increasing the information horizon directly correlates with the high signal turnover insight, helping lower annual churn to more sustainable levels.
2. **Added a long-term (180-day) residual momentum component to the composite signal.** — Diversifying the trend horizon beyond 60 days improves the robustness of the signal against regime shifts, addressing the clustered profit issue identified in the recency-weighted Martin ratio.
3. **Replaced the Brent-based regime filter with a volatility-of-volatility (vol-of-vol) constraint.** — Vol-of-vol is a structural proxy for tail risk and regime uncertainty, which provides a more consistent dampener than macro-external variables likely to suffer from regime-dependent noise.

