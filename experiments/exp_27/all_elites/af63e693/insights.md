# Factor `af63e693` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57a45479`; explore=`6d4d93e4`; inspirations=`19fc8e7b`, `e4ce2a54`

## Why this mutation
The signal structure is refined to improve risk-adjusted returns by incorporating volatility-scaling and optimizing trend-consistency. By moving from a static DECAYLINEAR(60) window to a faster 20-bar decay, we address the high autocorrelation issue, while the introduction of volume-weighted relative strength filters ensures higher signal robustness.

## Insights used
- [turnover_optimization] (beneficial) high
- [strategy_mutation] (beneficial) high
- [risk_management] (fragile) high

## Concrete changes from the parent
1. **Reduced temporal smoothing window and replaced static decay with a more responsive 20-bar DECAYLINEAR window.** — High autocorrelation (0.939+) was limiting the information horizon. Reducing the smoothing window frequency allows for quicker adaptation to microstructure shifts, directly addressing the high turnover and decay issues.
2. **Introduced volatility scaling by the inverse of Parkinson range-based volatility to stabilize alpha magnitude.** — Scaling by volatility normalizes the signal against periods of high, noisy dispersion, which should improve the Martin ratio and risk-adjusted performance by penalizing signals generated in high-volatility regimes.
3. **Integrated a volume-weighting filter by multiplying the signal by the ratio of current volume to its 60-day mean.** — This acts as a liquidity gate, ensuring that the signal relies on traded volume to confirm price moves, effectively penalizing signals with low market participation which are more likely to be noise.

