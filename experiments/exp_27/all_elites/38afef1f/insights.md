# Factor `38afef1f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed435038`; explore=`877924ad`; inspirations=`188b8969`, `fe81bbda`

## Why this mutation
I addressed the excessive lag and turnover issues by replacing the 75-bar DECAYLINEAR smoothing with a shorter 10-bar EMA and introducing a more responsive Amihud-based liquidity filter to replace the static inverse turnover. This refinement balances signal decay with predictive horizon while improving institutional flow capture, as recommended by the identified strategy mutations.

## Insights used
- [strategy_mutation][harmful][high]: The signal decay (75-bar) is too aggressive for the actual IC decay horizon (1.7 bars), causing excessive persistence without predictive power.
- [strategy_mutation][beneficial][medium]: The liquidity filter (1/turnover) is too simplistic. Replace with Amihud illiquidity (abs(ret)/value) to better separate institutional flow from noise and improve the signal's information content.
- [strategy_mutation][beneficial][low]: Include range-based volatility (Parkinson) in the scaling (vola_scale) instead of just TS_STD(ret). This better captures intraday risk and improves the Sharpe ratio of the beta-neutral book.

## Concrete changes from the parent
1. **Reduced temporal smoothing window to align with the observed IC decay horizon and replaced static turnover filtering with a dynamic Amihud-based liquidity measure.** — High churn and lag were penalizing the beta-neutral book. By shortening the smoothing window and using a more robust liquidity metric (abs(ret)/value), the factor becomes more responsive to institutional flow while maintaining cross-sectional stability.
2. **Integrated Parkinson range volatility into the risk-scaling normalization component.** — Using range-based volatility captures intraday risk better than simple return-based standard deviation, leading to more consistent signal scaling during turbulent market sessions.

