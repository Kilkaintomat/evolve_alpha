# Factor `c78bbf4b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`46c4199f`; explore=`a2c789b9`; inspirations=`b9e1567e`, `84457208`

## Why this mutation
The previous hybrid signals were noisy and suffered from high turnover due to over-aggregation and inconsistent scaling. This version pivots to a pure liquidity-flow mechanism, utilizing Amihud-based volume-weighted price impact and a macro-conditioned regime-switching alpha, which are structurally distinct from the over-saturated momentum/reversal families.

## Insights used
- The signal_turnover_ann is 218.6, causing a massive 0.547 fitness penalty. The DECAYLINEAR(200) is insufficient to stabilize the ranking. Use a stronger smoothing or lower frequency rank updates.
- Add a calendar-based or macro-conditioned component (e.g., interaction between USDRUB trend and stock return) to capture regime-specific alphas that are not momentum-based.
- Introduce a pure liquidity-flow mechanism (e.g., Amihud or volume-weighted price impact).

## Concrete changes from the parent
1. **Replaced the additive multi-component signal with a multiplicative liquidity-flow mechanism.** — By multiplying the idiosyncratic return by a liquidity-adjusted Amihud score, we prioritize high-conviction, low-noise signals and naturally dampen the influence of illiquid, erratic price movements.
2. **Integrated a macro-regime interaction term using a tanh-smoothed USDRUB trend.** — Replacing binary SIGN flips with a continuous tanh transformation allows the factor to adapt smoothly to FX-driven market regimes, preventing the abrupt signal reversals observed in previous versions.

