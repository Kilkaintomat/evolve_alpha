# Factor `32f8bc63` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c934ec5`; explore=`e69fe96e`; inspirations=`b452be60`, `db9e0467`

## Why this mutation
The current signal suffers from extreme turnover and low signal stability, leading to a high regularizer penalty. By introducing DECAYLINEAR to smooth the ranking and incorporating an Amihud liquidity-divergence component to improve alpha quality, we balance responsiveness with reduced trading costs while diverging from the noisy pure mean-reversion approach.

## Insights used
- turnover_reduction
- information_horizon
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a 5-bar DECAYLINEAR smoothing on the raw signal to reduce turnover.** — High turnover (279.5) and low autocorrelation (0.033) imply the signal is too volatile for the cost structure. Smoothing the signal stabilizes the ranking, significantly lowering transaction costs which are the primary drag on the fitness.
2. **Augmented the microstructure anomaly with a 20-bar Amihud liquidity-divergence measure.** — Simple price-VWAP deviation captures short-term pressure, but supplementing it with Amuhud liquidity-divergence better identifies structural microstructure frictions, increasing signal alpha (RankIC) and diversifying the signal source.

