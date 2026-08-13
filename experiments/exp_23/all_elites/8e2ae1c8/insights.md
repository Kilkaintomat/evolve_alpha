# Factor `8e2ae1c8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3b8036a4`; explore=`5a782c31`; inspirations=`38f1218d`, `35f2aa02`

## Why this mutation
The current factor suffers from high turnover and instability. I introduced exogenous conditioning via USDRUB volatility to modulate the momentum signal and replaced the brittle Parkinson regime gate with a broader macro-volatility adjustment to improve stability across market regimes.

## Insights used
- turnover_reduction
- performance_decay
- signal_diversification

## Concrete changes from the parent
1. **Introduced USDRUB volatility as a macro-regime modulator for momentum.** — Adding a macro-tilt through USDRUB volatility allows the factor to dampen momentum exposure during periods of high currency stress, reducing turnover and improving performance stability.
2. **Increased smoothing of the signal from EMA(3) to EMA(10).** — High turnover metrics (124.5) were penalizing fitness; increasing the EMA window effectively filters noise and lowers the turnover penalty.
3. **Simplified the gap_alpha term by removing the pow(1.5) transform.** — Non-linear power transforms on noisy microstructure signals often lead to overfitting; restoring linearity improves rank stability and reduces style correlation.

