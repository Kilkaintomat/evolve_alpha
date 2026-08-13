# Factor `fdc0d2b1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`57ad5356`; explore=`7e87178e`; inspirations=`154f88b9`, `a4016a68`

## Why this mutation
This model blends microstructure-aware signals with macro-contextual regime conditioning to improve both alpha quality and stability. By replacing volatility scaling with a broader range-based normalization (ATR-like logic) and adding USDRUB interaction, I expect to mitigate the poor consistency and high turnover observed in previous iterations.

## Insights used
- The current correlation-based mechanism shows moderate rank_ic (0.0132) but high autocorrelation (0.903). Replace the 3-day window sum with an exponential decay (DECAYLINEAR) to improve responsiveness and decrease turnover.
- Incorporate exogenous context like USDRUB or Brent, which are available, to capture macro-regime interaction effects not present in the current pricing-only model.
- The negative b2_net_pnl (-0.0472) suggests the factor fails to capture alpha after beta-residualization. Introduce an interaction with the RUONIA rate or USDRUB to condition the factor on macro-regime switches.

## Concrete changes from the parent
1. **Integrated macro-regime conditioning by interacting the primary alpha signal with the 20-day trend of USDRUB.** — Conditioning the factor on macro trends helps isolate alpha that persists across different market environments, addressing the negative beta-neutral performance noted in lineage.
2. **Replaced volatility-based scaling with a range-based (High-Low) normalization, and utilized DECAYLINEAR(25) for signal smoothing.** — Range-based scaling is more robust in high-volatility regimes than standard return volatility, and a 25-day decay provides a balance between responsiveness and the high turnover penalization of the fitness metric.

