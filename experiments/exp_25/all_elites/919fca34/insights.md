# Factor `919fca34` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`67fb8e92`; explore=`63fe94c9`; inspirations=`4fa38f87`, `cdcd9f3e`

## Why this mutation
This model synthesizes microstructure price-VWAP pressure with volatility-normalized liquidity measures, addressing the high turnover and noise issues observed in previous generations. By adopting a dual-decay mechanism, we stabilize the signal persistence while maintaining responsiveness to liquidity-driven reversals.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a dual-decay signal mechanism: a fast signal (5-bar) for capturing regime-sensitive microstructure shocks and a slow trend (60-bar) for persistence.** — Decoupling the signal components allows the factor to react quickly to liquidity friction while maintaining long-term stability and reducing unnecessary turnover.
2. **Added Parkinson volatility range normalization to the price-VWAP pressure signal.** — Normalizing by intraday range effectively filters noise from the institutional pressure signal, improving signal-to-noise ratio and Rank ICIR.

