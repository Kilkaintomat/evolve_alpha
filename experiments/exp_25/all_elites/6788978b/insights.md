# Factor `6788978b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1b347e06`; explore=`e44ff79b`; inspirations=`1e725c2a`, `32f7d33e`

## Why this mutation
This mutation preserves the microstructure 'price-pressure' insight while introducing a macro-conditioned volatility term to decorrelate from momentum and increase robustness. By incorporating a trend-based scaling of the price-pressure residual, the factor captures regime-dependent liquidity exhaustion, effectively addressing the style saturation and high turnover seen in the lineage.

## Insights used
- mechanism_discovery
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Integrated macro-conditioned liquidity pressure: multiplied price-to-VWAP deviation by a long-term USDRUB trend.** — Adding a macro trend (USDRUB) scales the microstructure alpha, allowing the factor to adapt to broader market regimes. This decorrelates the signal from purely momentum-based strategies, reducing style_max_corr and improving tail risk management.
2. **Increased signal smoothing window and applied Rank normalization.** — Expanding the DECAYLINEAR smoothing window to 60 bars significantly reduces signal churn (turnover), which is critical for meeting the ~10x annual turnover target. Rank normalization further stabilizes the cross-sectional distribution.

