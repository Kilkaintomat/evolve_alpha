# Factor `ede1424a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`da561aea`; explore=`dd727b0c`; inspirations=`382a06fa`, `ff1c3a44`

## Why this mutation
The current factor suffers from high signal turnover due to aggressive microstructure signals. I have introduced a volatility-adjusted scaling mechanism and extended the smoothing window to 60 days, incorporating a macro-regime tilt to prioritize signal persistence and reduce turnover-related costs.

## Insights used
- High signal turnover (120.3) is significantly penalized, dragging down fitness. The penalty mechanism (rank_signal - 0.5 * penalty) is too volatile; increase EMA window or replace penalty with a smoother constraint.
- The factor relies on raw price returns. Introduce a macro-conditioned tilt using recent USDRUB or Brent trends to adjust the factor sign, capturing regime-dependent cross-sectional moves not present in pure return reversals.
- The current raw_factor combines standardized components via simple addition. Use non-linear blending (e.g., SIGNEDPOWER or Rank-based blending) to prevent outliers in the pressure component from skewing the cross-section.

## Concrete changes from the parent
1. **Extended signal smoothing window to 60 days and implemented non-linear rank-based blending.** — Extending the EMA window reduces signal churn and minimizes the turnover penalty, while rank-based blending prevents microstructure outliers from skewing the cross-sectional distribution.
2. **Integrated an adaptive USDRUB-trend macro tilt.** — Conditioning the factor on the macro environment allows it to adjust its sign based on regime-consistent behavior, improving the factor's stability across different market conditions.

