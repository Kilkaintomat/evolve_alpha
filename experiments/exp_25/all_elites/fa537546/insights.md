# Factor `fa537546` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a666c137`; explore=`ce4d1e5a`; inspirations=`48c1b8c5`, `5057e72c`

## Why this mutation
The original TS_RANK(30) mechanism was highly style-correlated (0.927). I replaced it with a multi-factor interaction model capturing liquidity, price-volume dynamics, and macro-regime sensitivity, addressing the core issue of style crowding and poor Martin ratio while reducing turnover.

## Insights used
- The current TS_RANK(30) on close price is a style clone (style_max_corr=0.927). Mutation must shift to a non-momentum/reversal mechanism, such as liquidity-beta or macro-factor interactions, to avoid archive-cell crowding.
- Leverage cross-sectional volume-price interaction. Replace simple price ranking with a mechanism like VWAP vs Close ratio or abnormal volume shocks (volume/TS_MEAN(volume, 60)) to capture microstructure frictions.
- Include macro-conditioning. Use the sign of the recent trend in USDRUB or Brent to scale the cross-sectional factor, allowing the strategy to adapt to different market regimes.

## Concrete changes from the parent
1. **Replaced simple price ranking (TS_RANK) with a macro-conditional microstructure signal combining abnormal volume and price-VWAP divergence.** — Moving from a pure momentum style to a macro-conditioned microstructure model reduces style correlation and targets specific frictions (VWAP divergence and abnormal volume shocks) that persist across regimes.
2. **Introduced regime-scaling using the rolling sign of macro assets (USDRUB).** — Scaling the cross-sectional signal by macro-trends allows the portfolio selection to reorient based on changing market environments, reducing dependency on a single linear model.
3. **Applied EMA(120) decay to the final signal.** — Increased decay duration forces lower turnover, addressing the turnover penalty (turnover_reg) and improving signal stability (higher factor autocorrelation).

