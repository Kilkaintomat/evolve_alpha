# Factor `1663a350` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2e6f93a0`; explore=`73d7e15d`; inspirations=`b60bb413`, `c7d3116c`

## Why this mutation
The signal was improved by introducing a liquidity-aware non-linear interaction with price pressure to replace the stale additive momentum components. By applying a signed power transformation to the residualized returns and scaling with rolling turnover, we target both the turnover regularizer penalty and the saturation of rank information observed in previous iterations.

## Insights used
- [strategy_mutation][beneficial][high]
- [normalization_refinement][beneficial][medium]
- [turnover_optimization][harmful][high]

## Concrete changes from the parent
1. **Implemented a non-linear signal construction using sign(resid_ret) * sqrt(abs(resid_ret)) to enhance directional alpha capture.** — This transformation amplifies the impact of smaller residual movements while tempering outliers, preventing the signal from being dominated by extreme price spikes that typically lack persistence.
2. **Integrated 20-day rolling turnover ratio (turnover / median turnover) as a confidence weight for the microstructure signal.** — Using a short-term relative turnover metric captures sudden liquidity shocks rather than static ADV, allowing the factor to abstain or down-weight names during low-conviction regimes.
3. **Reduced DECAYLINEAR smoothing window to 30 bars to increase signal responsiveness.** — The previous 63-bar window was overly sluggish; 30 bars balances the need for lower turnover costs with the requirement for meaningful alpha capture over institutional cycles.

