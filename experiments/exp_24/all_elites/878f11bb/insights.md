# Factor `878f11bb` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f447400e`; explore=`59a4b5ae`; inspirations=`791e5f0d`, `52bb5199`

## Why this mutation
The parent program suffers from excessive signal churn (104.5 annual turnover) despite long smoothing windows, likely due to noise amplification from Parkinson volatility normalization. By replacing the noisy Parkinson-based std_adj with a more stable, rank-based volatility dampening and shifting to a 252-day beta-neutralization window, we improve signal durability and reduce turnover regularizer penalty.

## Insights used
- turnover_optimization
- risk_management
- normalization_tuning

## Concrete changes from the parent
1. **Replaced Parkinson-based volatility scaling with rank-based volatility dampening; specifically, replaced std_adj = np.sqrt(parkinson) + 1e-9 with a ZSCORE and RANK-based dampener.** — Parkinson volatility at the daily level is often too noisy, leading to extreme weights for volatile names. Rank-based dampening forces cross-sectional consistency and prevents signal weight explosion, improving Sharpe and reducing MDD.
2. **Extended beta-neutralization window from 60 to 252 days; specifically set the REGBETA(..., 252) window.** — A 60-day window for beta estimation is too sensitive to transient market noise, causing the signal to churn with short-term beta regime changes. Using a 252-day window stabilizes the idiosyncratic alpha component, leading to more durable RankICIR.

