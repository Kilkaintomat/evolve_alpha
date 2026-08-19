# Factor `ca5f5bbc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`cee72b8c`; inspirations=`f409f5c4`, `2e3ab6af`

## Why this mutation
This hybrid approach combines the price-based momentum logic from Parent 1 with the liquidity-sensitive volume dynamics of Parent 2, while incorporating smoothing to address turnover issues. By utilizing a decay-weighted volume differential and normalizing against price-based volatility, we aim to capture better residual returns while curbing the excessive turnover observed in the parents.

## Insights used
- turnover_reduction
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Integrated a decay-weighted volume differential to replace raw mean differences.** — Replacing raw TS_MEAN differences with DECAYLINEAR on volume volume differentials reduces signal noise and excessive turnover, helping to stabilize the factor ranking and lower the turnover regularizer.
2. **Normalized the signal using ZSCORE across the cross-section.** — Replacing absolute scaling factors with ZSCORE ensures the signal is comparable across stocks with different liquidity profiles, which improves cross-sectional rank correlation and mitigates the impact of volatility outliers.

