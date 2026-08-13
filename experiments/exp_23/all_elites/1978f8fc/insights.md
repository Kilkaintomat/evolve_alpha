# Factor `1978f8fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77afc7ee`; explore=`e788db0b`; inspirations=`cf3d1828`, `8b9d3c7a`

## Why this mutation
This evolution combines a robust liquidity-adjusted momentum core with a macro-conditioned regime-switching mechanism to address the consistency issues identified in the Martin_recency metric. By replacing raw price-based inputs with turnover-normalized volume signals and incorporating a USDRUB-trend adjustment, we reduce style correlation while enhancing resilience across different market cycles.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- The factor lacks a macro-conditioned tilt. Multiply the momentum component by a signed trend of USDRUB or Brent (e.g., TS_MEAN(delta(usdrub), 20)) to adapt to regime shifts.
- Using absolute volume as a liquidity proxy biases the factor toward large-cap stocks. Switch to turnover (volume / shares outstanding) for a more robust cross-sectional liquidity measure.

## Concrete changes from the parent
1. **Implemented a macro-conditioned regime tilt by multiplying the momentum factor by the 20-day trend of the USDRUB exchange rate.** — This introduces a structural link to FX-market dynamics, which helps the factor adapt to macro-regime shifts, improving consistency across historical blocks (Martin_recency).
2. **Switched liquidity normalization from absolute volume to turnover ratio (volume/shares_outstanding).** — Absolute volume biases the factor towards large-cap stocks. Turnover ratio provides a standardized, size-neutral liquidity proxy, diversifying the mechanism and reducing style crowding.

