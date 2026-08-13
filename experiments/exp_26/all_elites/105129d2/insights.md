# Factor `105129d2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`31e8b761`; explore=`e21a63bf`; inspirations=`bbad8201`, `5fd03043`

## Why this mutation
This model synthesizes the momentum-liquidity interplay found in Parent 1 with the multi-component normalization strategies suggested by the insights. By replacing rigid components with ZSCORE normalization and adding macro-regime filtering via USDRUB, it stabilizes the signal and reduces style correlation with existing momentum anchors.

## Insights used
- The current factor uses 60-day price trends which are highly correlated with momentum anchors (style_max_corr=0.716). Introduce a microstructure-based component like bid-ask spread proxies or overnight-intraday gap returns to lower style correlation.
- The 20.0 multiplier on the second leg dominates the factor. Use ZSCORE instead of SCALE to normalize the magnitude of the two components and prevent component dominance.
- The strategy lacks macro-conditioning. Multiply the final factor by the sign of the recent 20-day trend of USDRUB to capture regime-specific performance shifts.

## Concrete changes from the parent
1. **Replaced fixed-multiplier component weighting with dynamic ZSCORE-based cross-sectional normalization.** — Fixed multipliers (e.g., 20.0) lead to component dominance and skewed factor distribution. ZSCORE ensures each component contributes equally to the final cross-sectional rank, improving robustness.
2. **Integrated macro-regime conditioning using a 20-day USDRUB sign trend filter.** — Incorporating exogenous macro context (FX trends) allows the factor to flip or dampen exposure during regime shifts, directly addressing low recency performance and inconsistent Martin ratios.

