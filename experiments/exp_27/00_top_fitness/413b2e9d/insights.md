# Factor `413b2e9d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ce2197e`; explore=`04060a15`; inspirations=`fe81bbda`, `9e71cb36`

## Why this mutation
Increased signal responsiveness by reducing smoothing windows to address the high autocorrelation (0.996) and introduced USDRUB correlation as a parallel macro-gate to Brent to better capture Russian market sentiment regimes. These changes preserve the successful flow-gap mechanism while improving the factor's adaptation to recent volatility environments.

## Insights used
- [turnover_optimization][rigid][high]
- [macro_factor_extension][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 50 to 30 bars to lower signal persistence and increase reaction speed to liquidity shocks.** — High factor autocorrelation (0.996) limits the ability of the signal to react to regime shifts. Shortening the smoothing duration is expected to improve responsiveness and better align the signal with short-term market dynamics.
2. **Expanded the macro regime gate to include USDRUB currency correlation alongside Brent oil price correlation.** — Expanding the macro-gate allows the signal to modulate exposure based on both energy prices and currency stability, which are the two primary drivers of the Russian market; this should better isolate alpha during regime-specific moves.

