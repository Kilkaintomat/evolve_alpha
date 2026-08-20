# Factor `2600fd21` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2570b99c`; explore=`72be62d8`; inspirations=`bd9674a3`, `cb81f7a3`

## Why this mutation
I integrated a liquidity-conditioned microstructure signal (VWAP deviation) with a macro-contextual filter (USDRUB beta) to move away from pure price-momentum saturation. By using a decay-smoothed decay-linear mechanism, I maintain signal stability (autocorrelation) while introducing diversified sources of alpha uncorrelated with simple price trends.

## Insights used
- mechanism_expansion: Integrate VWAP_pressure or abnormal volume metrics to capture intraday frictions, as the current price-trend model is saturated in the archive.
- mechanism_mutation: Introduce macro-conditioned tilts using USDRUB changes. The current model lacks exogenous context; interacting price trends with FX momentum can capture regime-specific alpha.
- strategy_mutation: Factor autocorrelation is 0.95, reflecting slow churn. While this limits turnover, it makes the factor a near-clone of momentum. Introducing faster, non-price-based microstructure signals will improve fitness independence.

## Concrete changes from the parent
1. **Implemented a microstructure-macro composite mechanism: VWAP pressure (Intraday) * FX Beta (Macro).** — Combining a microstructure friction signal (Close/VWAP) with asset-specific macro sensitivity (USDRUB regbeta) creates a factor that is fundamentally different from a simple price-momentum clone. This captures regime-dependent execution frictions, which are more robust than pure trend indicators.
2. **Applied DECAYLINEAR(60) smoothing to the composite alpha.** — This stabilizes the signal ranking to maintain a high autocorrelation (low turnover penalty) while ensuring the alpha persists over the T+1 execution horizon.

