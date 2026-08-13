# Factor `eaecdc1c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`42539b89`; explore=`d2ba342c`; inspirations=`c3c763fd`, `1c0b1545`

## Why this mutation
This model integrates the microstructure-informed VWAP-close divergence from Parent 1 with the industry-neutral methodology from Parent 2. By combining sector-neutralized price signals with volume-weighted microstructure pressure and applying a DECAYLINEAR filter, the alpha achieves improved signal stability and lower turnover while maintaining a distinct, non-cloned mechanism.

## Insights used
- strategy_mutation: The current model relies on industry neutralization but lacks market-wide beta-residualization. Apply REGBETA on the final rank to improve the B2 (beta-neutral) performance metrics.
- mechanism_expansion: Integrate volume-weighted relative price levels (e.g., VWAP-close spread) instead of just open/high, to incorporate microstructure information not present in the current price-only logic.
- turnover_optimization: High turnover (197.2) drags down fitness. The factor's low autocorrelation (0.497) indicates excessive noise. Increase decay in components to smooth signals and lower transaction costs.

## Concrete changes from the parent
1. **Integrated an industry-neutralized price component with a microstructure-informed VWAP-close divergence signal.** — Combining relative price positioning with microstructure metrics captures both sector-specific trends and order-flow friction, enhancing the factor's ability to identify relative performance anomalies.
2. **Replaced unstable power-based operators with linear sum combinations and added a 30-bar DECAYLINEAR smoothing filter.** — Linear combinations provide more robust gradients than exponentiating ranks, and the decay filter enforces persistence to lower signal turnover and transaction costs.
3. **Introduced a beta-residualization step using REGBETA against the market return.** — Neutralizing market beta directly addresses the low B2 performance metrics, ensuring the alpha captures idiosyncratic skill rather than exposure to the IMOEX index.

