# Factor `2d98218f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fe34191`; explore=`cc92a648`; inspirations=`915e6589`, `37f416dd`

## Why this mutation
I am integrating a microstructure-based price-pressure signal (close/vwap) with the existing volume-weighted momentum to differentiate from pure momentum traps. By adding a regime-aware volatility normalization, I aim to improve consistency across different market phases, addressing the poor martin_recency score.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.964) and signal_turnover_ann (50.5) suggest the trend-quality signal is too sticky; reduce window size or combine with a faster-moving component to improve responsiveness.
- [mechanism_expansion][beneficial][high]: Add volume-price interaction (e.g., CORR(volume, ret)) to the current price-only trend signal; current reliance on simple close-price R-squared is style-limited.
- [strategy_mutation][beneficial][high]: The signal is too similar to pure momentum (style_max_corr=0.212). Subtract the beta-adjusted component using REGBETA(c, mkt_ret, 30) to improve beta-neutral book (b2) performance.

## Concrete changes from the parent
1. **Incorporated microstructure price-pressure (close/vwap divergence) and beta-neutralization via REGBETA.** — This reduces the style correlation with pure momentum by isolating idiosyncratic price behavior and ensuring the factor is not just a proxy for market beta, directly improving the B2 book performance.
2. **Implemented adaptive cross-sectional normalization using ZSCORE scaled by volatility-adjusted volume.** — This addresses the inconsistency (martin_recency) by dampening the influence of outliers while preserving the relative ranking signal during high-volatility regimes.

