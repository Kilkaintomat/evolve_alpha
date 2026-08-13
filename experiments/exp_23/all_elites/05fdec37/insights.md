# Factor `05fdec37` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7db99463`; explore=`6605082b`; inspirations=`c5f5d208`, `5f69cdb7`

## Why this mutation
I am introducing a volatility-adjusted momentum mechanism that incorporates a liquidity-dampening mask and a smoother regime adjustment logic. This addresses the high turnover and negative Martin ratio observed in the lineage by replacing crude signal multipliers with robust cross-sectional normalization and term-structure-aware filters.

## Insights used
- The signal has high annual turnover (160.6) and moderate autocorrelation (0.516). Switching from active ZSCORE ranking to a slower-decaying rank framework would reduce turnover costs and improve the fitness regularizer.
- The regime adjustment 1.0 / (fx_vol + 1e-6) uses the inverse of a rolling standard deviation. This creates extreme sensitivity during low-volatility regimes; applying a soft-clip or log-normalization would stabilize the signal.
- The factor relies on raw residual momentum (120-day) combined with VWAP divergence. The negative Martin ratio (-2.882) suggests the strategy suffers from intermittent, deep drawdowns; introduce a volatility-term structure filter.

## Concrete changes from the parent
1. **Replaced the volatile inverse-volatility regime adjustment with a log-normalized multiplier.** — Applying log(vol + 1) instead of 1/vol prevents extreme signal scaling when market volatility is very low, which previously led to signal instability.
2. **Replaced ZSCORE with a rank-based clipping mechanism for cross-sectional normalization.** — ZSCORE is sensitive to outliers in smaller sub-universes; ranking ensures a bounded distribution, significantly reducing turnover and improving fitness consistency.
3. **Introduced a volatility-term-structure filter on idiosyncratic returns.** — Filtering momentum signals by the stability of their idiosyncratic dispersion helps avoid high-drawdown regimes, addressing the negative recency-weighted Martin ratio.

