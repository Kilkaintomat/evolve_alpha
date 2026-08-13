# Factor `393f545b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`526c8d38`; explore=`23b2a05d`; inspirations=`82651b54`, `82c635e6`

## Why this mutation
This evolution addresses the excessive signal churn (turnover_ann=193.2) by replacing the 180-day EMA with a robust 252-day decay-weighted smoothing window and introducing an explicit liquidity-constrained weighting mechanism. I am also tightening idiosyncratic alpha isolation by lengthening the beta estimation window, ensuring systemic sensitivity is captured with lower noise floor.

## Insights used
- turnover_optimization
- parameter_tuning
- mechanism_introduction

## Concrete changes from the parent
1. **Replaced the 180-day EMA smoothing with a 252-day DECAYLINEAR smoothing to reduce churn regularizer penalties.** — High turnover (193.2) was the primary fitness killer. A longer, decay-weighted filter suppresses reactive noise without completely killing the information horizon, effectively lowering the turnover regularizer penalty.
2. **Replaced the 60-day static beta with a 126-day REGBETA estimation window.** — Short-window beta estimation is noisy and leads to frequent position flips. A 126-day (half-year) window provides a more stable, regime-aware estimate of systemic sensitivity, improving the quality of the isolated idiosyncratic return.
3. **Introduced a volatility-weighted Amihud illiquidity factor using a 20-day rolling window.** — Integrating Amihud illiquidity (absolute return/volume) directly targets the cost-of-execution anomaly. This provides a structural reason for price persistence (liquidity friction) rather than relying on pure price-momentum.

