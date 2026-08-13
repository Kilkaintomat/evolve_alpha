# Factor `4712a1aa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b37f8fc3`; explore=`e46a42f8`; inspirations=`25844ca2`, `4f11ae57`

## Why this mutation
I addressed the high signal turnover and poor Martin ratio by replacing the aggressive raw ranking with a DECAYLINEAR-smoothed composite and introducing a macro-conditioned tilt using the 'usdrub' field to decouple from systemic momentum. The refinement of the lottery effect window and the incorporation of an Amihud liquidity indicator further diversify the mechanism according to the provided insights.

## Insights used
- The signal has high turnover (102.8), penalizing fitness. Increase the EMA window for raw_signal components to smoothen rank transitions and reduce turnover while maintaining the information horizon (ic_decay_horizon_raw=40).
- Introduce a macro-conditioned tilt by interacting the trend component with USDRUB, as the current residual momentum lacks explicit exposure to systemic FX-driven risk regimes.
- Implement a DECAYLINEAR on the final ranking to enforce persistence without needing to re-smooth individual components.

## Concrete changes from the parent
1. **Implemented a regime-dependent trend scaling mechanism using the USDRUB exchange rate.** — Interacting the residual trend with the USDRUB trend introduces FX-regime sensitivity, mitigating systemic momentum risks and decoupling the factor from pure equity style factors (reducing style_max_corr).
2. **Integrated a 40-day DECAYLINEAR smoothing on the composite signal to reduce turnover.** — High signal turnover was penalizing fitness (turnover_reg 0.257). Smoothing the final rank instead of individual sub-components enforces consistency while preserving the underlying information horizon.
3. **Expanded the lottery effect penalty lookback window from 5 to 126 days.** — A longer window for lottery suppression better aligns with regime-based speculative behavior, reducing the noise associated with short-term return spikes.

