# Factor `eb09e25a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4860fa5a`; explore=`46340f35`; inspirations=`856b7297`, `87041cb9`

## Why this mutation
The current model suffers from extreme signal turnover (216.2), which destroys fitness due to the turnover penalty. By increasing the smoothing window (EMA/WMA) and incorporating a more robust liquidity-adjustment mechanism, we lower churn while keeping the microstructure edge.

## Insights used
- strategy_mutation
- liquidity_adaptation

## Concrete changes from the parent
1. **Increased signal smoothing horizon using longer-window WMA_CN and EMA. Specifically increased WMA_CN window from 60 to 120 and EMA Parkinson window from 20 to 60.** — Extending the smoothing window significantly reduces signal churn (autocorr impact) and lowers execution costs, directly targeting the turnover_reg penalty identified in the insights.
2. **Replaced raw volume-weighting with a liquidity-decay factor based on median Amihud. Added an explicit distance-to-high (TS_MAX) filter to gate activity during unstable regimes.** — This stabilizes the signal against liquidity shocks and improves Martin_recency by avoiding high-volatility/drawdown regimes where liquidity-driven signals often break down.

