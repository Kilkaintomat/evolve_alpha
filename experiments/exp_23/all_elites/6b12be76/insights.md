# Factor `6b12be76` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8a2b5977`; explore=`adc74e75`; inspirations=`3922b5de`, `6d5f1d44`

## Why this mutation
I am synthesizing microstructure-based signals with macro-conditioned filters to improve idiosyncratic alpha capturing, while simultaneously reducing the DECAYLINEAR window to increase responsiveness to regime shifts. This approach balances the persistence required for turnover reduction with the agility needed to capture intraday gaps and macro-driven trends.

## Insights used
- strategy_mutation
- mechanism_design
- style_diversification

## Concrete changes from the parent
1. **Integrated macro-conditioned trend filtering by scaling the signal with the Brent trend (directional bias).** — Adding a macro-regime filter helps reduce style correlation and isolates the alpha signal from regime-agnostic noise, while diversifying sources beyond pure price/volume data.
2. **Reduced DECAYLINEAR smoothing window from 20 to 10 days.** — The previous signal was overly persistent and slow to react (autocorr ~0.99). Reducing the lookback window improves responsiveness while the remaining smoothing prevents extreme high-frequency churn.
3. **Incorporate overnight return components (Open vs previous Close).** — Overnight gaps often contain distinct risk-premia signals; blending this with microstructure VWAP friction captures a broader range of the alpha signal than price data alone.

