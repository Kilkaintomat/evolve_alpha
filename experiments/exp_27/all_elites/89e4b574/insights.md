# Factor `89e4b574` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c9a6f942`; explore=`a5e18336`; inspirations=`2f18fde5`, `b56eb511`

## Why this mutation
The prior mechanism was overly sluggish due to a 40-day decay and linear-only interactions, leading to high autocorrelation. By introducing a non-linear interaction (pressure * sign(flow)) and a shorter (15-day) decay window, we capture transient microstructure inefficiencies while minimizing turnover churn, directly addressing the identified high MDD and poor Martin ratio.

## Insights used
- The factor has excessive autocorrelation (0.995) and slow IC decay (15.5). This indicates the signal is too sluggish, leading to high turnover costs. Reduce the 40-bar DECAYLINEAR window.
- The signal combines flow, pressure, and liquidity linearly. Introduce a cross-sectional product or non-linear interaction (e.g., pressure * sign(flow)) to capture regime-dependent price dynamics.
- The 30-day CORR(ret, val) used in 'flow' is too long, causing lag. Shorten the window to 10-15 bars to improve responsiveness to recent shifts in institutional volume-price correlation.

## Concrete changes from the parent
1. **Shortened the institutional flow window from 30 to 12 days and the temporal smoothing decay from 40 to 15 days.** — Reducing these windows directly addresses the sluggishness of the signal, allowing for faster adaptation to regime shifts and improving the decay horizon.
2. **Replaced linear summation with a non-linear interaction term: (pressure * SIGN(flow)).** — By interacting price pressure with the sign of institutional flow, we differentiate between noise-driven intraday swings and sustained institutional accumulations, enhancing signal robustness.

