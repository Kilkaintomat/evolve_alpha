# Factor `54832166` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b40791e`; explore=`eea11bdf`; inspirations=`e37a0ef4`, `c6c543d5`

## Why this mutation
The signal was improved by incorporating volatility scaling and path-quality filtering to directly address the Martin ratio and turnover penalties. By replacing additive macro components with a non-linear interaction and conditioning on both Parkinson volatility and signal consistency, the mechanism becomes more robust to regime changes and noise.

## Insights used
- Factor turnover is high (34.1 vs preferred ~10), causing significant fitness penalty.
- Parkinson Range Volatility (log_range) provides good noise normalization, but the 20-day mean is reactive.
- Current signal relies on additive combination of microstructure and macro. Interaction effects (multiplicative) are better captured by non-linear kernels like SIGNEDPOWER or rank-based interaction (e.g., combining ZSCORE(vwap_pressure) * ZSCORE(gap)).

## Concrete changes from the parent
1. **Integrated adaptive volatility scaling using Parkinson range volatility.** — Normalizing by Parkinson volatility provides a more robust estimate of microstructure noise than standard close-to-close volatility, allowing the signal to discount noisy intraday periods.
2. **Replaced additive signal components with a non-linear rank-based interaction kernel.** — Combining components using ZSCORE(RANK(A)) * ZSCORE(RANK(B)) captures tail interactions better than additive blends, and reduces sensitivity to outlier values in individual microstructure metrics.
3. **Increased signal temporal smoothing via DECAYLINEAR from 63 to 126 bars.** — Extending the smoothing window to a full half-year cycle reduces factor churn ('signal_turnover_ann') and aligns the alpha mechanism with longer-term structural frictions rather than fleeting microstructure noise.

