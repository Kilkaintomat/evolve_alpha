# Factor `1be18579` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5e18336`; explore=`b304dd98`; inspirations=`8c375afa`, `dd8770a9`

## Why this mutation
I integrated an intraday microstructure signal (Open-to-Close return) to capture frictions, combined it with a rank-normalized flow proxy to ensure stability, and applied a non-linear interaction with price-range volatility to differentiate noise from institutional activity. This approach targets improved signal responsiveness and cross-sectional robustness, addressing the identified autocorrelation and RankIC shortcomings.

## Insights used
- [strategy_mutation][beneficial][high]: Add an intraday vs overnight component (e.g., open-to-close vs close-to-open returns).
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional product or non-linear interaction (e.g., pressure * sign(flow)).
- [parameter_tuning][fragile][medium]: The 30-day CORR(ret, val) used in 'flow' is too long, causing lag. Shorten the window to 10-15 bars.

## Concrete changes from the parent
1. **Integrated intraday microstructure signal using Open-to-Close returns.** — Exploits microstructure frictions occurring during the core trading session that simple daily return correlations miss, providing a more granular signal for reversals.
2. **Replaced long-window flow proxy with a shorter-term (15-bar) window and introduced a non-linear product interaction.** — Shortening the window reduces signal lag, while multiplying the flow signal by the volatility-adjusted pressure component captures regimes where volume-price behavior is most predictive.
3. **Added price-range volatility normalization to the composite signal.** — Conditioning the flow signal with High-Low/Close range helps filter out noise-driven volatility, ensuring the rank is based on institutional conviction rather than transient range expansions.

