# Factor `0ff4822b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fdc0d2b1`; explore=`c49d9ad1`; inspirations=`daebda2b`, `ccdaa1c7`

## Why this mutation
The previous signal failed due to extreme over-smoothing and ineffective macro-conditioning. This version introduces a robust microstructure mechanism based on Amihud illiquidity proxy and volume-price divergence, coupled with non-linear scaling to improve RankIC and capture regime-specific mean reversion.

## Insights used
- The alpha uses pure residual momentum (30-day window). Since this is a saturated family, pivot to a microstructure signal like the Amihud illiquidity proxy or Corwin-Schultz spread interaction.
- The ZSCORE(smoothed) output is standard; however, the fitness is negative. Apply SIGNEDPOWER to the signal to amplify extreme cross-sectional values before ranking, potentially increasing RankIC.
- Signal turnover is 11.0, exceeding the 10x target. Increase the DECAYLINEAR window from 120 to 200 bars to stabilize rankings and reduce transaction costs, as rank_ic is near zero.

## Concrete changes from the parent
1. **Implemented Amihud illiquidity proxy as a structural weighting factor for residualized returns.** — Amihud captures price-impact sensitivity, which is a structural feature that often persists longer than momentum signals, helping to distinguish between liquidity-driven and information-driven price moves.
2. **Replaced simple momentum with volume-price divergence, scaled by a non-linear SIGNEDPOWER transformation.** — Signed power amplification helps emphasize high-conviction signals in the tails, which improves cross-sectional ranking discrimination when raw signals are noisy.
3. **Extended smoothing windows to 200 bars and applied rank-neutralization.** — Expanding the decay window reduces turnover regularizer penalties, ensuring the factor remains within the target churn range while focusing on slower, more persistent microstructure anomalies.

