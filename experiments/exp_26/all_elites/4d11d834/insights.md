# Factor `4d11d834` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3d467cee`; explore=`73ecfa1e`; inspirations=`3c92e39f`, `b641fbef`

## Why this mutation
I am introducing a path-quality filter using the RSQUARE_T of price against time to improve signal stability, and replacing the linear macro-gate with a sign-based regime switch to reduce over-dampening. This addresses the poor RankIC and high turnover regularizer while preserving the successful microstructure decomposition.

## Insights used
- The factor utilizes a cross-product of overnight/intraday returns and volume conviction. The low RankIC (0.0005) suggests the current interaction is noisy. Shift towards non-linear volume interactions.
- The macro_gate (USDRUB trend) is linear and potentially over-dampens. Consider replacing with a regime-switch based on the sign of the trend rather than magnitude to sharpen selection.
- The current alpha lacks path-quality features. Introduce a trend-strength component (e.g., RSQUARE_T of price against time) to filter out regime-less periods that dilute IC.

## Concrete changes from the parent
1. **Replaced linear macro-gate with a sign-based regime switch (using SIGN instead of 1+trend).** — Linear gates often over-dampen in low-volatility regimes; a sign-based switch provides a binary yet robust signal modulation that prevents dilution of the alpha.
2. **Integrated an RSQUARE_T path-quality filter to bias selection toward consistent trends.** — Filtering by trend consistency (R-squared) removes regime-less, noisy periods that inflate turnover without contributing to consistent IC.
3. **Shifted to a 10-bar DECAYLINEAR smoothing window for improved frequency capture.** — Reducing the smoothing window from 20 to 10 bars increases the signal capture frequency, compensating for the high information decay observed in recent lineages.

