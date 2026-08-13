# Factor `3e304395` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`79e71138`; explore=`f7855849`; inspirations=`deddb5cc`, `73af7c4d`

## Why this mutation
I am introducing a macro-conditioned liquidity mechanism that combines structural regime sensitivity with stable, long-memory microstructure signals. By replacing the short-term 7-day momentum component with a 60-day volume-weighted trend and USDRUB-regime sensitivity, I aim to simultaneously improve signal persistence (autocorrelation) and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover is excessive (113.9), causing a 0.285 drag on fitness. Replace high-churn momentum components with longer-memory signals to improve rank autocorrelation above 0.9 and lower turnover costs.
- [mechanism_change][beneficial][medium]: Introduce macro-conditioned tilts by interacting existing returns with USDRUB or Brent price changes. This aligns the portfolio with structural regime shifts rather than relying on pure price-momentum, improving the Martin ratio.

## Concrete changes from the parent
1. **Implemented a macro-sensitive liquidity momentum factor using 60-day EMA of volume-weighted returns interacted with USDRUB trends.** — Standard momentum is prone to high turnover and crowding; by using a 60-day EMA and conditioning on exchange rate regimes, we capture more stable structural information, which reduces turnover costs and improves consistency across regimes.
2. **Replaced short-term price deltas with a normalized 60-day volume-weighted price trend.** — Expanding the look-back window reduces noise and sensitivity to daily liquidity shocks, directly targeting the high turnover issues observed in the lineage.

