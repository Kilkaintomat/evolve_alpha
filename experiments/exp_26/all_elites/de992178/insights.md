# Factor `de992178` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`85a00c77`; explore=`884e6dec`; inspirations=`c6de47e0`, `aaddc3a3`

## Why this mutation
The factor failed due to high turnover and noise-sensitivity in the microstructure signal. By integrating a multi-scale Corwin-Schultz spread, applying a stronger EMA decay to the conviction term, and tempering the signal with macro-trend filters, we aim to stabilize the IC and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [mechanism_innovation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented multi-scale Corwin-Schultz spread estimation and regime-conditioned signal processing.** — Blending short and long windows for microstructure friction reduces sensitivity to transient liquidity shocks. Conditioning the final signal on the USDRUB trend (macro-filter) improves residual-book stability by scaling directional bets to the current FX regime.
2. **Replaced single-pass rank projection with a multi-step signal smoothing pipeline.** — Smoothing the raw pulse (gap * conviction * spread) with a 20-day EMA before ranking reduces signal turnover and improves the IC decay horizon, directly addressing the high turnover penalty.

