# Factor `1a312405` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`975c4f25`; explore=`5057e72c`; inspirations=`9da8676b`, `cffca043`

## Why this mutation
I integrated microstructure liquidity metrics (Amihud-like turnover pressure) to replace the weak macro-conditioning and addressed the high churn by optimizing the smoothing kernel. By switching to a weighted fusion of specific price-volume anomalies, the model better isolates idiosyncratic signals while lowering the penalty-heavy autocorrelation.

## Insights used
- [turnover_optimization][beneficial][medium]
- [mechanism_expansion][beneficial][high]
- [policy_bias_optimization][rigid][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity pressure metric and weighted it against price-volume interactions using rolling IC contributions.** — The current model lacked structural microstructure features. By adding a liquidity-weighted pressure term, we capture idiosyncratic alpha that was previously masked by market-wide noise, improving the predictive signal.
2. **Reduced EMA smoothing window from 90 to 25 and added a non-linear CLIP on abnormal volume.** — High autocorrelation (0.986) indicates over-smoothing, which hurts IC decay and responsiveness. Reducing the window while capping outliers in turnover ensures the signal stays active without burning unnecessary turnover costs.

