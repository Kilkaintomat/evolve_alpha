# Factor `619733cd` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`329ccc1c`; explore=`cc5d9ff1`; inspirations=`24e7aa19`, `ad4f8ad9`

## Why this mutation
Increased the EMA smoothing window and added volatility normalization to improve signal stability and reduce turnover, directly addressing the high turnover and churn issues identified in the insights. These refinements preserve the successful microstructure-liquidity mechanism while mitigating the regime-specific noise that hurt tail-risk performance.

## Insights used
- The signal turnover (24.0) is too high for a 'slow' ranking goal, causing a significant fitness drag (turnover_reg: 0.060). Increase the EMA smoothing window from 60 to 250 to reduce churn.
- The Martin ratio is low (-1.384), indicating poor tail-risk management. Introduce a volatility-scaling term (TS_STD) in the denominator to normalize liquidity shocks by recent price volatility.
- The current signal uses a linear interaction (neutral_signal * raw_liquidity), which may overemphasize outliers. Use SIGNEDPOWER or LOG to dampen extreme liquidity-impact values and improve RICIR.

## Concrete changes from the parent
1. **Increased the EMA smoothing window from 60 to 250 and added SIGNEDPOWER to the signal construction.** — Increasing the EMA window significantly reduces signal churn to better align with the 'slow' ranking target, thereby reducing turnover costs. Applying SIGNEDPOWER to the liquidity-impact term dampens the influence of extreme outlier observations, which improves the signal's information consistency.
2. **Introduced a volatility normalizer (1 / (TS_STD(ret, 20) + 1e-6)) to the signal structure.** — Normalizing the signal by trailing volatility dampens liquidity shocks during high-volatility regimes, which helps protect the book against inconsistent performance and improves the Martin ratio.

