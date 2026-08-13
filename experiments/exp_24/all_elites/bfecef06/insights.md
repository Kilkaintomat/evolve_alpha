# Factor `bfecef06` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b06aa2c3`; explore=`8c14cdf5`; inspirations=`9058fe78`, `fac7110b`

## Why this mutation
Acting on the insights that price-volume correlation is too noisy and turnover is excessive, I am introducing an Amihud-inspired liquidity factor to capture microstructure friction and replacing the over-smoothed EMA(10) with a more robust, liquidity-weighted decay mechanism. This hybrid approach preserves the Parkinson volatility normalization while pivoting from transient price-volume correlation to a more structural, liquidity-based anomaly.

## Insights used
- [turnover_optimization]
- [signal_decay]
- [mechanism_mutation]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidty mechanism by dividing ruble turnover by return magnitude.** — Replacing purely price-volume correlation with a liquidity-based factor (Amihud) allows the model to identify stocks with higher microstructure friction, which often predicts superior risk-adjusted returns.
2. **Increased signal smoothing from EMA(10) to DECAYLINEAR(60).** — The previous EMA(10) was too responsive to daily noise, leading to excessive turnover. DECAYLINEAR(60) provides a more stable, information-rich lookback that respects the 0.9 autocorrelation threshold necessary to minimize turnover costs.

