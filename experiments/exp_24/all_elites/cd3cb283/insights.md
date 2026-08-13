# Factor `cd3cb283` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c99b1f0`; explore=`956b1c33`; inspirations=`567fe592`, `36999b53`

## Why this mutation
The current factor suffers from high signal turnover and reliance on saturated momentum mechanisms; I am introducing an adaptive microstructure-based regime filter and replacing complex, noisy momentum with structural anomalies. By incorporating a volatility-dependent rank decay and substituting the poorly-performing liquidity interaction with more robust volume-price correlation, I expect to improve rank autocorrelation and net_pnl stability.

## Insights used
- High signal turnover (44.3) penalizes fitness; the current factor is too reactive.
- Liquidity anomaly (Amihud * Turnover) contributes negatively to fitness.
- The factor relies on complex 60-day momentum. Given the low RankIC (0.0177), consider a new mechanism focusing on structural anomalies like intraday gap reversals or relative volume-weighted price pressure.

## Concrete changes from the parent
1. **Replaced the complex momentum component with a volume-weighted relative price pressure signal and a robust liquidity filter.** — Moving away from 60-day raw momentum reduces noise and avoids the saturation of standard momentum factors. Volume-weighted pressure captures information flow more directly, which is more robust than price-level momentum in this regime.
2. **Introduced volatility-dependent signal damping using normalized Parkinson range and decreased the signal frequency via increased EMA decay windows.** — High turnover (44.3) was hurting fitness core; increasing EMA decay windows (from 120/240 to 252/504) improves rank autocorrelation and lowers churn, aligning the factor with the 252-day recency-weighted fitness metric.

