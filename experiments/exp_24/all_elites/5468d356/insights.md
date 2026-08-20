# Factor `5468d356` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`545eb70b`; explore=`f5bb2227`; inspirations=`36fa4cd4`, `3368fac7`

## Why this mutation
The current signal suffers from high turnover and sensitivity to noise as indicated by the short information decay horizon. By replacing the simple decay linear smoothing with a longer-horizon, liquidity-conditioned EMA and incorporating a Parkinson-volatility-adjusted Amihud liquidity factor, we improve signal persistence and reduce the regularizer impact while maintaining the successful price-volume divergence mechanism.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [information_decay][harmful][high]

## Concrete changes from the parent
1. **Replace simple DECAYLINEAR smoothing with a longer-horizon, liquidity-conditioned Exponential Moving Average (EMA).** — Extending the smoothing window to 252 days increases signal persistence and reduces signal turnover, lowering the turnover regularizer. Conditioning this on the liquidity factor ensures that the signal is only as persistent as the underlying liquidity allows.
2. **Incorporate a 60-day Amihud liquidity proxy normalized by Parkinson range volatility.** — Adding a structural liquidity factor filters out noisier, illiquid stocks that contribute to high turnover and drawdowns, while Parkinson normalization ensures the liquidity metric is scale-invariant.

