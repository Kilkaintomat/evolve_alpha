# Factor `eab90f1f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6225a488`; explore=`319d3270`; inspirations=`926bd9cd`, `23b0995b`

## Why this mutation
This factor improves upon basic momentum by combining volume-weighted execution pressure (VWAP vs Close) with long-term trend smoothing via decay operators. It replaces the high-churn 6-day reversal with a structural microstructure signal that captures liquidity-informed price discrepancies.

## Insights used
- [mechanism_exploration][beneficial][medium]
- [style_diversification][beneficial][high]
- [turnover_optimization][fragile][medium]

## Concrete changes from the parent
1. **Replaced raw return lookbacks with a VWAP-to-Close execution pressure signal, normalized by historical volume.** — Moving from raw price returns to VWAP-Close spread captures short-term microstructure execution stress, which is more robust than simple return momentum and less prone to the rapid decay of price-only signals.
2. **Applied a DECAYLINEAR operator to the execution signal to reduce turnover.** — Smoothing the signal with a linear decay window over 40 bars significantly reduces the signal noise and turnover regularizer penalty, as the original signals were overly reactive to daily noise.

