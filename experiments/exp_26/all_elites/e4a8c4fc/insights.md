# Factor `e4a8c4fc` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`41b2adb7`; explore=`bee5edcc`; inspirations=`45637f83`, `cb7f027f`

## Why this mutation
The signal exhibits excessive turnover and low autocorrelation, indicating that the 60-day EMA trend is too reactive. By introducing a longer-term persistence filter and rebalancing the weights between momentum and the microstructure-based reversal signal, we aim to penalize churn while maintaining the IC gains established by the volume-weighted momentum component.

## Insights used
- turnover_optimization
- threshold_tuning
- volatility_scaling

## Concrete changes from the parent
1. **Increased signal persistence by replacing 60-day EMA with a 120-day DECAYLINEAR for trend momentum.** — The current 60-day trend is too reactive, leading to high turnover. A longer, decay-weighted window emphasizes historical conviction over immediate noise, which should lower churn and regularizer penalties.
2. **Increased the weight of the Microstructure reversal component in the synthesis.** — The current reversal signal is underweighted (-0.3) relative to its alpha potential, causing the model to rely too heavily on momentum risk. Increasing this weight helps hedge momentum exhaustion.
3. **Applied a power-of-2 transformation to the Parkinson vol_gate.** — The linear vol_gate is insufficient at penalizing extreme volatility regimes, leading to poor martin_recency. Squaring the gate makes it more aggressive in suppressing high-risk, volatile names.

