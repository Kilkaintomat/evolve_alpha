# Factor `c5f5d208` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c58c09e3`; explore=`d5842fac`; inspirations=`7dd1a8e7`, `33a2853d`

## Why this mutation
I integrated an overnight gap mechanism to differentiate the alpha signal, combined with aggressive smoothing using DECAYLINEAR(..., 20) and a filter for residual volatility to improve signal persistence and reduce turnover. These changes address the high-turnover/noise sensitivity identified in the lineage, leveraging the 'Path Quality' and 'Overnight' themes to improve library diversity.

## Insights used
- High signal_turnover_ann (171.3) significantly penalizes fitness.
- Introduce an overnight gap signal (OPEN/CLOSE-1) as a new mechanism.
- Introduce a cross-sectional filter based on rolling TS_STD of the residual returns to exclude high-dispersion, unreliable names from the ranking entirely.

## Concrete changes from the parent
1. **Integrated an overnight gap return signal (OPEN/CLOSE-1) to capture information distinct from standard momentum.** — Overnight returns provide an independent alpha source that diversifies the strategy away from crowded price-based momentum, decreasing style_max_corr.
2. **Added a residual volatility filter using TS_STD to exclude high-dispersion assets from the ranking.** — Filtering out names with unreliable volatility profiles improves the stability of the long-only book and enhances consistency across different market regimes.
3. **Increased signal smoothing by applying a short-window DECAYLINEAR to the final combined alpha signal.** — This reduces the high-frequency churn and aligns the signal with more persistent structural anomalies, lowering the turnover penalty.

