# Factor `86ac325a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5ab777b`; explore=`bc28df45`; inspirations=`f6b662a2`, `752dd0fe`

## Why this mutation
The model refines the microstructure signal by incorporating an intraday gap component and a reactive Parkinson-based volatility scaling, and it balances responsiveness with turnover by using normalized ZSCORE components to prioritize high-liquidity, low-impact names. This approach addresses the high collinearity and over-damping issues of the predecessor while maintaining low turnover through better signal calibration.

## Insights used
- [strategy_mutation] (beneficial) (medium): The exec_pressure signal uses VWAP but ignores the intraday gap (Open-Close).
- [volatility_scaling] (fragile) (medium): range_vol uses a 20-day standard deviation of log high/low. This is a lagging volatility measure. Consider coupling with a more reactive Parkinson estimator (un-smoothed) to capture sudden volatility shocks.
- [threshold_tuning] (fragile) (medium): The signal combines three components additively via multiplication. Given the low RankIC (0.0058), the normalization of these components is likely unbalanced. Scale each component via ZSCORE before multiplying.

## Concrete changes from the parent
1. **Integration of an overnight return component (Open-Close gap) into the microstructure signal.** — Adding (open - close_prev_close) / close_prev_close helps diversify the signal away from pure intraday microstructure, capturing information from the overnight period.
2. **Replacement of smoothed range volatility with a reactive Parkinson range estimator.** — Using the high-low range directly instead of a 20-day rolling standard deviation allows the signal to react immediately to sudden intraday volatility shocks.
3. **Normalization of signal components via ZSCORE before multiplication.** — Z-scoring components ensures that signals with different scales contribute equally to the final ranking, preventing one component from dominating due to magnitude differences.

