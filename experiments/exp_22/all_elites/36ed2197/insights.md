# Factor `36ed2197` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e9350316`; explore=`ff8096b7`; inspirations=`1870ab1e`, `5274a981`

## Why this mutation
The existing factor suffers from excessive signal turnover and high style correlation. By transitioning to a lower-frequency, macro-conditioned trend model and implementing Z-score normalization for volatility, the mechanism is made more robust to regime shifts and market noise.

## Insights used
- strategy_mutation
- mechanism_design
- parameter_tuning

## Concrete changes from the parent
1. **Implemented Z-score normalization for the Parkinson volatility term structure.** — Replacing raw volatility scaling with Z-scores prevents extreme values from skewing the signal, creating a more uniform cross-sectional ranking.
2. **Integrated an USDRUB-trend macro filter into the residual momentum component.** — Conditioning momentum on the local macro environment helps identify regime-persistent trends, reducing overfitting to noise.
3. **Extended lookback windows to 252+ days and flattened composite weights.** — Increasing lookbacks stabilizes the signal, significantly reducing churn and turnover costs, which is critical for long-only books.

