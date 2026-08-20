# Factor `845569cc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62a17803`; explore=`c1e2d7ac`; inspirations=`2f52a0ce`, `f8f1f15c`

## Why this mutation
The signal suffers from high turnover and sensitivity to noise. By replacing the short-term VWAP divergence with a combined liquidity-adjusted volume-price signal and increasing the smoothing stability, we aim to reduce the turnover regularizer penalty while maintaining the regime-aware macro-sensitivity established in the parent strategy.

## Insights used
- [strategy_mutation]beneficialhigh
- [turnover_optimization]harmfulhigh
- [strategy_mutation]beneficialhigh

## Concrete changes from the parent
1. **Introduced a liquidity-conditioned microstructure signal by combining VWAP divergence with a relative volume anomaly.** — By scaling the mean-reversion signal (c/vwap - 1) by abnormal volume (volume / TS_MEAN(volume, 60)), the factor now filters for high-conviction liquidity-driven moves rather than noise, which increases predictive signal quality.
2. **Increased signal smoothing horizon from 20 to 60 days using DECAYLINEAR to reduce turnover.** — High turnover was identified as a major fitness drag (turnover_reg: 0.163). A longer decay horizon smooths the signal, reducing the frequency of rank reversals and lowering the turnover regularizer penalty.

