# Factor `6a7b2efe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`33e0d803`; explore=`f837b192`; inspirations=`64f9e0b9`, `c49901ce`

## Why this mutation
The signal turnover is excessive (120.7), limiting net PnL despite strong Rank IC. By replacing simple momentum with a volatility-dampened conversion and extending decay, we expect to stabilize signal churn and improve the net-pnl capture.

## Insights used
- High signal_turnover_ann (120.7) relative to factor_autocorr_raw (0.69) suggests excessive churn. Use longer smoothing windows in DECAYLINEAR or EMA to lower signal turnover and improve net pnl.
- The current alpha combines momentum and liquidity. Integrate a 'gap behavior' component (e.g., overnight/intraday return sign mismatch) as a separate alpha source to diversify the signal library.

## Concrete changes from the parent
1. **Integrated an overnight-intraday sign-mismatch filter into the raw alpha calculation.** — Adding a sign-mismatch feature captures mean-reversion tendencies when overnight and intraday trends diverge, reducing reliance on pure momentum and diversifying the alpha source.
2. **Increased the DECAYLINEAR smoothing window from 90 to 180 bars.** — Extending the smoothing window reduces high-frequency signal churn, addressing the high turnover regularizer penalty while maintaining the long-term trend persistence required for the strategy.

