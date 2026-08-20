# Factor `0575934a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`deddb5cc`; explore=`79e71138`; inspirations=`73af7c4d`, `cffca043`

## Why this mutation
I addressed the observed high signal turnover and style correlation by replacing raw price delta with a microstructure-informed signal, using the Parkinson range for volatility and volume-weighted price trends. I introduced a DecayLinear smoothing mechanism to stabilize the factor ranking and reduce transaction costs, aligning the signal with the objective of persistent, low-churn anomalies.

## Insights used
- [turnover_optimization][rigid][high]
- [mechanism_design][beneficial][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced simple price momentum with a liquidity-weighted volatility-normalized intensity signal; specifically, used (close - SHIFT(close, 20)) multiplied by turnover, normalized by the Parkinson range.** — This switch from raw momentum to a liquidity-adjusted signal targets microstructure frictions, reducing style correlation while capturing information diffusion more robustly than simple price-level changes.
2. **Implemented temporal smoothing using DECAYLINEAR to stabilize the signal ranking.** — Previous iterations suffered from excessive turnover (118.9). Applying a linear decay filter over a 20-bar window smoothes the cross-sectional ranks, directly combating the turnover regularizer penalty.

