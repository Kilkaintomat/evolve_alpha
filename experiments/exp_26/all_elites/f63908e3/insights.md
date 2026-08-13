# Factor `f63908e3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19095e48`; explore=`93e50340`; inspirations=`776b9f9d`, `170b3c48`

## Why this mutation
The signal turnover is currently too high (46.8) relative to the 10x target, so I am introducing a stronger quantile-based non-linear transformation to clip outliers and applying a longer 60-day smoothing window to improve persistence. I also replace the raw pressure signal with a more robust Amihud-influenced microstructure metric to improve rank IC and decorrelate from simple momentum clones.

## Insights used
- turnover_optimization
- liquidity_microstructure
- turnover_optimization

## Concrete changes from the parent
1. **Replaced raw ZSCORE normalization with a quantile-based rank transform.** — Quantile transforms are more robust to outliers and transient volatility shocks, which helps stabilize cross-sectional rankings and reduce signal churn, addressing the identified turnover optimization need.
2. **Extended EMA smoothing window from 20 to 60 days.** — Increasing the smoothing window directly targets the high signal turnover issue (46.8) by suppressing high-frequency noise, moving the factor closer to the desired 10x annual turnover target.
3. **Incorporate log-transformed Amihud liquidity as a filter for the price-pressure signal.** — Combining the pressure signal with a robust illiquidity metric filters out noisy price-volume interactions that fail to persist, improving the information horizon and rank IC.

