# Factor `c9c913b3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`02254831`; explore=`5d94bf87`; inspirations=`6aea9453`, `a519c5b4`

## Why this mutation
Increased signal persistence by replacing volatile 126-day Parkinson normalization with a smoother EMA-based liquidity filter to address high turnover; introduced a cross-sectional rank of the gap signal to remove scale-sensitivity and improve consistency (martin_recency).

## Insights used
- [turnover_reduction][harmful][high]
- [signal_decomposition][beneficial][low]
- [robustness_tuning][fragile][high]

## Concrete changes from the parent
1. **Replaced Parkinson volatility normalization with a smoother 60-day EMA of log-transformed volume to dampen signal noise and reduce turnover.** — Parkinson volatility was introducing microstructure noise into the denominator; switching to volume-based normalization provides a more stable scaling factor that reduces signal churn and improves turnover metrics.
2. **Applied cross-sectional RANK to the gap return component before blending.** — Raw gap returns are highly sensitive to outliers; applying RANK standardizes the cross-sectional distribution of this component, improving signal robustness and consistency across market regimes.

