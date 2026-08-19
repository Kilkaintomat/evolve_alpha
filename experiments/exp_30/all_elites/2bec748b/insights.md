# Factor `2bec748b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`328fe90e`; explore=`165362ee`; inspirations=`3b15289a`, `d5f09d3b`

## Why this mutation
The current model suffers from high turnover and near-zero RankIC. I have replaced the noisy overnight reversal component with a more stable volume-weighted idiosyncratic return residual and increased the smoothing window to 120 bars to lower turnover regularizer costs, while adding a Parkinson volatility filter to stabilize the ranking.

## Insights used
- [turnover_optimization][harmful][high]
- [signal_decomposition][beneficial][medium]
- [strategy_mutation][neutral][high]

## Concrete changes from the parent
1. **Increased signal smoothing horizon and introduced Parkinson range normalization; specifically changed DECAYLINEAR from 60 to 120 bars and scaled by the 60-bar Parkinson range.** — Increasing the decay window significantly reduces signal turnover, lowering the regularizer penalty, while Parkinson normalization provides a more robust volatility filter than simple raw scaling, enhancing signal stability.
2. **Replaced overnight gap reversal with a volume-weighted idiosyncratic return residual.** — Overnight gap reversal was identified as a noisy component. Substituting it with a volume-weighted residual helps focus on idiosyncratic returns that are supported by liquidity, improving RankIC alignment.

