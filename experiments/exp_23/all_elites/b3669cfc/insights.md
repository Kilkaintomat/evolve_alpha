# Factor `b3669cfc` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`87270fc6`; explore=`6290d99b`; inspirations=`ae0de154`, `88f744ca`

## Why this mutation
The current factor suffers from excessive signal churn (66.4) and negative beta-neutral performance. By replacing the EMA smoothing with a longer-horizon DECAYLINEAR, removing the inefficient beta-residualization, and switching the final ranking to a SCALE (z-score) normalization, we stabilize the signal and improve the RankICIR as per the insights.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (66.4) is significantly elevated compared to the target (approx 10). The current EMA(10) is insufficient to constrain churn.
- [strategy_mutation][harmful][high]: B2_net_pnl is negative (-0.28). The factor relies heavily on beta-momentum (resid_ret), which is currently misaligned with residual performance.
- [strategy_mutation][rigid][medium]: The factor returns RANK(score) - RANK(vol_ratio). This ranking mechanism causes the low factor_autocorr_raw. Switch to a z-score normalization (SCALE) to preserve magnitude information.

## Concrete changes from the parent
1. **Replaced short-horizon EMA with a longer, persistence-oriented decay filter.** — High turnover metrics identified the EMA(10) as a weakness; switching to DECAYLINEAR(..., 60) enforces a longer memory, reducing signal churn and improving the turnover regularizer component of fitness.
2. **Removed beta-residualization in favor of raw return-based alpha components.** — The negative B2_net_pnl indicated that residualization against market beta was producing noisy or counterproductive signals in this regime; focusing on raw price signals allows for cleaner microstructure alpha.
3. **Switched from cross-sectional RANK to SCALE (standardized z-score) for signal normalization.** — RANK strips out signal magnitude differences. SCALE preserves these differences while maintaining cross-sectional stationarity, allowing for better distinction between high and low conviction names in the ranking.

