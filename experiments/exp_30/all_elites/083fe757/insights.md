# Factor `083fe757` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ab9b9cc9`; explore=`b65b2140`; inspirations=`d0adbe5d`, `f4527a45`

## Why this mutation
I am introducing a liquidity-conditioned momentum signal by combining the idiosyncratic momentum with an Amihud-inspired liquidity proxy, while simultaneously extending the decay window to 60 bars to reduce turnover. This balances the high-performing momentum logic with the need for better microstructure alignment and cost control.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.999, indicating an extremely stagnant ranking. The 60-bar DECAYLINEAR is too heavy, causing the signal to lose predictive power. Reduce decay window to 5-10 bars.
- [style_diversification][rigid][high]: style_max_corr (0.896) indicates the factor is a near-clone of existing momentum styles. Introduce a new liquidity-based interaction, like Amihud or volume-weighted price impact, to reduce style correlation.
- [turnover_regularization][fragile][medium]: The factor_autocorr_raw (0.966) is very high, yet turnover is 518. This mismatch suggests the signal is flipping ranks too often in a specific subset of stocks. Use RANK() at more intervals.

## Concrete changes from the parent
1. **Introduced an Amihud-based liquidity scaling factor to the idiosyncratic momentum term.** — By scaling momentum by the inverse of the Amihud liquidity measure (abs_ret / value), we prioritize signals in more liquid stocks and dampen signals where price movement is driven by noise, reducing style correlation and improving cost-adjusted returns.
2. **Adjusted the signal smoothing decay window to a moderate 40-bar interval.** — A 10-bar window was too short and caused excessive churn, while 60 bars was too stagnant. 40 bars provides a more balanced trade-off between signal persistence and information decay.

