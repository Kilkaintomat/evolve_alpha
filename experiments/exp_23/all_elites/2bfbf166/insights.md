# Factor `2bfbf166` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`66ac3c23`; explore=`c1aa45bf`; inspirations=`391cc1b6`, `496ff073`

## Why this mutation
I am introducing a volatility-adjusted liquidity score to stabilize the signal against noisy micro-regimes, while simultaneously shortening the smoothing window to better capture the alpha decay identified in the lineage. By replacing the global macro filter with a stock-specific beta-residualized mechanism, I expect to improve RankICIR consistency and mitigate the negative Martin ratio.

## Insights used
- High factor_autocorr_raw (0.975) and signal_turnover_ann (24.5) indicate the 20-bar EMA smoothing is too sluggish. The information decay (5.4 bars) suggests alpha is faster than the smoothing window.
- The residualization step subtracts beta * mkt_ret AFTER the macro-filter, which may re-introduce unintended market exposure. Subtract beta-residual components earlier in the pipeline.
- Improve the Martin ratio (-2.839) by introducing a non-linearity to the VWAP spread, such as an absolute value or power transform, to specifically target extreme institutional price deviations.

## Concrete changes from the parent
1. **Shortened the EMA smoothing window from 20 to 10 bars.** — Reducing lag allows the factor to capture alpha before it decays, directly addressing the low decay horizon observed in previous lineage.
2. **Shifted the beta-residualization process earlier in the signal pipeline.** — Residualizing before applying macro-filters and composite combinations ensures the signal remains market-neutral throughout, preventing unintended beta leakage.
3. **Introduced an absolute value transformation to the VWAP spread and normalized liquidity metrics using rolling volatility.** — Non-linear transformations highlight extreme institutional price pressure, while volatility scaling prevents high-risk, low-conviction regimes from polluting the ranking.

