# Factor `b9bf96a1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77c3943f`; explore=`043ec230`; inspirations=`ba7499e5`, `4d17db06`

## Why this mutation
I integrated a cross-sectional Z-score normalization for the gap anomaly to improve signal stability, increased the DECAYLINEAR smoothing window to reduce costly turnover, and balanced the momentum components by weighting the slower signal higher to capture persistent alpha. These changes address the high turnover regularizer and inconsistent Martin ratio identified in the lineage.

## Insights used
- turnover_optimization
- feature_engineering
- parameter_tuning

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 12 to 21 bars.** — This reduces signal churn and autocorrelation, directly addressing the excessive turnover penalty while enforcing a longer information horizon.
2. **Applied ZSCORE normalization to the gap_anomaly signal before composite rank calculation.** — Normalizing the gap component prevents extreme values from skewing the cross-sectional distribution, resulting in a more robust and stable signal.
3. **Shifted weights in the residual trend signal toward the slower 40d component (0.2/0.8 split).** — Focusing on the slower trend component captures more persistent idiosyncratic alpha, reducing the impact of noise-driven short-term reversals.

