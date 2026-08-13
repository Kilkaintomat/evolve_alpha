# Factor `94ef4e31` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2b49ef61`; explore=`368f35e9`; inspirations=`d54947c2`, `b63cacf7`

## Why this mutation
I am introducing a non-linear interaction term by calculating the signed power of residual returns to capture momentum convexity, while simultaneously replacing the static median volume floor with a dynamic, volatility-adjusted liquidity threshold to improve coverage during market stress. These changes address the high MDD and style correlation reported in recent metrics while maintaining the robust microstructural foundation.

## Insights used
- mechanism_expansion
- drawdown_reduction
- liquidity_tuning

## Concrete changes from the parent
1. **Introduced a signed power transformation on idiosyncratic residuals to capture non-linear momentum effects; specifically applying np.sign(x) * np.abs(x)**1.5.** — Linear momentum models often saturate; non-linear scaling of residuals helps differentiate potential high-conviction momentum from noise, which should lower style_max_corr.
2. **Replaced static median-based liquidity floor with a volatility-weighted dynamic threshold; specifically using vol.rolling(60).mean().** — Static liquidity thresholds fail in regime shifts; dynamic scaling based on recent volatility ensures coverage remains stable and relevant to current market microstructure.

