# Factor `45d933c6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9bcd927d`; explore=`6b29e68d`; inspirations=`19fc8e7b`, `dd8770a9`

## Why this mutation
The refined signal integrates Parkinson volatility for normalization and replaces static weights with dynamic volume-price correlations to capture institutional liquidity regimes. This balances turnover stability with microstructure sensitivity to better adapt to market dynamics.

## Insights used
- [mechanism_expansion][beneficial][medium]
- [threshold_tuning][rigid][medium]
- [turnover_optimization][harmful][high]

## Concrete changes from the parent
1. **Integrated Parkinson volatility normalization using a 20-bar rolling window to dynamically scale the signal based on intraday dispersion.** — Normalizing by range-based volatility rather than standard price volatility captures the intraday regime better, preventing high-volatility noise from skewing the ranking.
2. **Replaced static scaling of volume-price interactions with TS_CORR(close-open, volume) over a 30-bar window.** — Static scalars are prone to regime changes; using a dynamic correlation allows the factor to automatically adjust intensity based on whether volume and price move in harmony.
3. **Reduced the smoothing window to 40 bars from 60 and switched to DECAYLINEAR.** — Shortening the decay horizon improves responsiveness to microstructure persistence, mitigating the low IC decay horizon observed while simultaneously helping to lower turnover churn.

