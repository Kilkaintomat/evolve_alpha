# Factor `36d856c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dd48bcef`; explore=`30e629cb`; inspirations=`3377434e`, `81ec65e2`

## Why this mutation
Leveraging the observed volatility sensitivity and turnover drag, I stabilized the ranking by increasing the smoothing window and introduced a macro-regime gate on the microstructure anomaly to improve risk-adjusted returns. This addresses the high turnover and drawdown issues identified in Parent 2 while maintaining the successful RankIC-positive components.

## Insights used
- turnover_optimization
- volatility_scaling
- mechanism_expansion

## Concrete changes from the parent
1. **Increased the primary smoothing window from DECAYLINEAR(60) to DECAYLINEAR(120) and reduced volatility scaling window to 20 bars.** — Increasing the decay window directly addresses high signal turnover (the 0.075 regularizer penalty), while shorter-horizon volatility scaling makes the factor more responsive to recent regime shifts, improving the quality of the microstructure normalization.
2. **Added a regime-adaptive macro interaction using a 60-bar EMA trend of Brent oil prices.** — Incorporating exogenous macro-conditioning gates the microstructure alpha, ensuring the long-short book is only active during regimes where such anomalies persist, thus helping to flatten drawdowns and improve the Martin ratio.

