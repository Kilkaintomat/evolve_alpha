# Factor `a95ba132` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`159efd09`; explore=`07eb98bd`; inspirations=`ef9dbd23`, `3c4c1aa5`

## Why this mutation
The current factor suffers from extreme persistence (autocorr 0.967) and lack of idiosyncratic skill (negative B2). I am replacing the slow momentum-gap additive logic with a cross-sectional interaction between abnormal volume and residual returns to capture non-linear alpha and improve idiosyncratic focus.

## Insights used
- Factor autocorr is 0.967, indicating an extremely slow, low-churn signal. The mechanism relies too heavily on persistent momentum.
- The beta-neutral book (b2_net_pnl -0.191) significantly underperforms the long-only book. The factor is effectively capturing market beta proxy rather than idiosyncratic skill.
- Change the mechanism to a cross-sectional interaction (e.g., RANK(momentum) * RANK(volume)) to capture non-linear alpha potential.

## Concrete changes from the parent
1. **Replaced additive signal construction with a cross-sectional interaction of rank-transformed signals.** — Moving from linear arithmetic to rank-interactions allows the model to capture non-linear relationships between variables like abnormal volume and residual returns, reducing the reliance on simple trend persistence and improving style diversity.
2. **Introduced a residualized return component alongside an abnormal volume filter.** — By explicitly calculating beta-residual returns and filtering by abnormal volume (volume vs 60-day median), the factor shifts towards identifying idiosyncratic price moves coupled with high conviction, addressing the poor B2 performance.

