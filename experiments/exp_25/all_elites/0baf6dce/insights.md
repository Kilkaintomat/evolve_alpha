# Factor `0baf6dce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e2d4d08a`; explore=`23ee227e`; inspirations=`1b347e06`, `e44ff79b`

## Why this mutation
Acting on the harmful high turnover and rigid momentum-only signal, I am integrating a macro-contextual filter (USDRUB trend) and optimizing the liquidity-volatility signal. This balances the successful microstructure-volatility mechanism from the lineage with a needed regime-aware component to improve rank_icir_recency and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]: Current signal (close/vwap) captures intraday pressure but turnover is too high (108.4). Introduce a decay-weighted momentum filter or combine with lower-turnover signals to improve fitness.
- [strategy_mutation][beneficial][high]: The signal lacks macro-contextual conditioning. Integrate correlation with Brent or USDRUB changes to capture regime-specific cross-sectional tilts.
- [strategy_mutation][beneficial][medium]: Factor relies solely on price-vwap divergence. Add a volume-based penalty, such as Amihud illiquidity or abnormal volume, to filter low-confidence regimes and improve Martin ratio.

## Concrete changes from the parent
1. **Integrated an overnight-to-intraday momentum filter with macro-trend conditioning; specifically scaled the primary signal by the 60-day trailing mean change of USDRUB.** — Adding macro-contextual conditioning (USDRUB) filters the signal based on FX-sensitive regimes, which adds a structural reason for factor persistence. This addresses the lack of macro-contextual conditioning identified in the insights.
2. **Refined liquidity penalty using a turnover-scaled volatility ratio; replaced simple volatility with a 60-day DECAYLINEAR volume-scaled Parkinson range vol.** — Volume-scaled volatility penalizes names with poor liquidity-to-volatility ratios, effectively filtering out noise-dominated regimes and improving Martin ratio consistency.

