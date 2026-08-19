# Factor `5558bd2d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`82579af3`; explore=`f409f5c4`; inspirations=`c0574e5b`, `cee72b8c`

## Why this mutation
This model integrates price-volume liquidity dynamics (VWAP vs Close) with overnight gap decomposition to capture reversal alpha while smoothing turnover via EMA. By normalizing the signal with ZSCORE, we reduce dependence on broad market beta and improve cross-sectional dispersion, addressing the performance bottlenecks identified in both parent programs.

## Insights used
- strategy_mutation
- mechanism_shift
- performance_bottleneck

## Concrete changes from the parent
1. **Integrated a liquidity-conditioned reversal signal using the VWAP-to-Close ratio, smoothed by an EMA to control turnover.** — Moving away from simple price SMA patterns towards volume-weighted price structures better captures liquidity-driven intraday reversal anomalies while reducing excessive churn.
2. **Incorporated an overnight gap component (Open/Prev Close) and normalized the final signal using ZSCORE.** — Overnight gaps provide independent information from intraday movements; normalization ensures the cross-sectional ranking is stable, improving RankIC against the beta-residual return.

