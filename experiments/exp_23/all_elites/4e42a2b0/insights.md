# Factor `4e42a2b0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`12539f1a`; explore=`d73067c4`; inspirations=`344fed6a`, `b5ca8251`

## Why this mutation
I am introducing a volume-price correlation signal to capture liquidity-driven price pressure and replacing the brittle DECAYLINEAR(21) smoothing with a more responsive EMA(12) to improve the ic_decay_horizon. I am also substituting the high-volatility Parkinson gate with a simpler, more robust ZSCORE-based volatility regime filter to stabilize ranking across different market phases.

## Insights used
- strategy_mutation: Improve selection_pnl by adding a volume-price correlation component (e.g., CORR(ret, volume, 20)). This would capture liquidity-driven price pressure, an underexplored mechanism compared to the current momentum-reversal blend.
- policy_bias_optimization: Factor autocorrelation (0.965) is excessive, leading to higher style crowding. Reducing the 21-bar DECAYLINEAR smoothing window would lower autocorrelation and potentially improve the recency-weighted RankICIR.
- threshold_tuning: The 5.0 intensity in the liq_gate creates a binary-like cliff in coverage. Replacing the sigmoid with a softer linear scaling or Z-score normalization will smooth cross-sectional transitions and improve coverage stability.

## Concrete changes from the parent
1. **Added a volume-price correlation factor to capture liquidity pressure; used CORR(ret, volume, 20) as the signal component.** — Volume-price interplay is a strong, underexploited mechanism that tracks institutional order flow impact. Adding this diversifies the alpha beyond simple price-based momentum.
2. **Reduced signal smoothing window from 21-bar DECAYLINEAR to 12-bar EMA; also re-calibrated the liquidity gate sigmoid intensity.** — High autocorrelation (0.965) was dragging down short-term skill; shorter smoothing improves the RankIC decay horizon, while softer gate parameters stabilize coverage.
3. **Replaced Parkinson range-squared volatility gate with a more stable standard-deviation based ZSCORE gate.** — The Parkinson gate was too sensitive to intraday noise, causing Martin recency degradation. A ZSCORE of volume-weighted volatility provides a more robust regime filter.

