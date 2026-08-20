# Factor `fd1379de` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7db99463`; explore=`c5f5d208`; inspirations=`9dde0518`, `97bc74f0`

## Why this mutation
The signal structure is refined by replacing the unstable VWAP-divergence weight with a more robust, liquidity-adjusted cross-sectional mechanism, and by incorporating a short-term reversal component to diversify the signal against the crowded momentum regime. This hybrid approach preserves the effective structural momentum and regime-adjustment components while introducing targeted anomalies to improve consistency (Martin ratio).

## Insights used
- strategy_mutation
- policy_bias_optimization
- signal_mechanics

## Concrete changes from the parent
1. **Replaced the VWAP-divergence value-weighting with a liquidity-adjusted cross-sectional mechanism using Amihud-style illiquidity penalty.** — The original value-weighted divergence contributed to style crowding. By directly penalizing illiquidity, we improve the robustness of the long-only book and reduce noise sensitivity in smaller names.
2. **Integration of a short-term reversal component (20-day) to complement the long-term structural momentum.** — This diversification helps mitigate the high style correlation with canonical momentum benchmarks and adds counter-trend resilience to the alpha generation process.
3. **Normalized the macro-volatility adjustment using a logarithm transformation.** — Applying log(1 + vol) to the macro-regime denominator prevents extreme spikes in volatility from disproportionately scaling the entire alpha signal, creating a more stable and adaptive risk-management mechanism.

