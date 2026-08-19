# Factor `76c9a9fd` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ab9b9cc9`; explore=`8dafca62`; inspirations=`d0adbe5d`, `f013b837`

## Why this mutation
I am replacing the saturated GTJA #52 style-clone mechanism with a liquidity-conditioned intraday momentum signal. By separating overnight gaps from intraday price pressure and normalizing via ZSCORE, I aim to create a distinct, regime-robust signal that addresses the high turnover and poor consistency of the original.

## Insights used
- [strategy_mutation][harmful][high]: The current mechanism (GTJA #52) is a style clone (style_max_corr=0.956) with high turnover (675.6). It lacks unique alpha. Replace the price-range ratio with a liquidity-conditioned momentum-reversal hybrid.
- [mechanism_design][beneficial][high]: The factor ignores volume. Introduce turnover-weighted price deviations (e.g., VWAP vs close) to capture liquidity-based pressure. Current price-only logic is saturated and redundant.
- [strategy_mutation][beneficial][medium]: The factor relies on raw price differences. Apply cross-sectional ZSCORE to the final output to ensure the ranking is distributionally stable across the 50-stock cross-section.

## Concrete changes from the parent
1. **Replaced price-range ratio with an intraday liquidity-pressure signal, defined as the divergence between VWAP and Close, weighted by the intraday return.** — The original GTJA #52 was saturated and high-turnover. Integrating volume-price divergence provides a mechanism grounded in microstructure friction, which is less crowded and offers superior alpha potential.
2. **Added ZSCORE normalization to the cross-sectional factor and adjusted decay to 60 bars.** — ZSCORE ensures the distribution is stable for the long-only book, while 60-bar smoothing reduces turnover churn, fitting the fitness regularizer requirements and improving persistence.

