# Factor `feba6d8d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7eaa9a6`; explore=`789d4dd6`; inspirations=`81ec65e2`, `ab7dba7b`

## Why this mutation
The signal turnover was identified as a critical bottleneck (fitness regularizer). I have increased the EMA window from 10 to 60 to enforce long-term persistence and reduce turnover, while adding a volume-weighted trend component to capture directional momentum, addressing the decay horizon issues.

## Insights used
- The current price-VWAP divergence is purely mean-reverting. Introduce a macro-conditioning filter using USDRUB or BRENT trends to sign the divergence, leveraging regime-based alpha rather than unconditional reversion.
- Signal turnover is excessive (108.9). Increasing the EMA window from 10 to 40-60 bars will significantly reduce churn and improve the fitness regularizer without sacrificing the residual momentum signal.
- The factor lacks directional persistence (IC decay horizon is 1.0). Combine the VWAP divergence with a volume-weighted trend component to capture directional momentum alongside microstructure reversion.

## Concrete changes from the parent
1. **Increased the smoothing horizon of the microstructure factor from 10 to 60 bars.** — High churn directly eats into the Martin ratio via the turnover regularizer. Increasing the window forces the alpha to focus on persistent institutional flows rather than daily microstructure noise, improving the stability of the beta-neutral book.
2. **Added a volume-weighted price trend component conditioned by USDRUB macro-trends.** — Combining mean reversion (VWAP divergence) with trend-following (volume-weighted price change) provides a multi-dimensional alpha. Macro-conditioning the trend by USDRUB helps identify regimes where the trend is structurally supported, reducing spurious signals.

