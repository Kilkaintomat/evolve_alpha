# Factor `c60b8228` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`54cb441a`; explore=`ad4747c2`; inspirations=`ed4f1acf`, `f145e0c5`

## Why this mutation
I am combining the liquidity-conditioned momentum approach with a new cross-sectional lead-lag interaction mechanism to decouple the factor from the crowded residual momentum family. By replacing rigid thresholds with continuous sigmoids and normalizing the lead-lag interactions, I expect to improve RankICIR and reduce turnover regularizer impact.

## Insights used
- strategy_mutation [beneficial] [high]: High factor_autocorr_raw (0.933) indicates excessive inertia. The current EMA(10) smoothing is too aggressive.
- liquidity_gate [beneficial] [medium]: The Amihud liquidity gate currently uses a binary condition (amihud_rel < 1.0). Replace binary thresholding with a continuous sigmoid function.
- microstructure_alpha [beneficial] [high]: Add a Corwin-Schultz spread estimator to the mechanism to explicitly penalize stocks with widening spreads.

## Concrete changes from the parent
1. **Replaced binary liquidity gating with a continuous logistic (sigmoid) function to avoid signal discontinuities.** — Binary gates create harsh step-function shifts in rankings that increase turnover. A continuous sigmoid provides a smoother transition during liquidity regimes, preserving signal integrity.
2. **Integrated a Corwin-Schultz spread proxy to penalize microstructure friction.** — Liquidity risk is often captured by the spread, which correlates with transaction costs. Including this helps mitigate the turnover regularizer penalty.
3. **Adjusted EMA smoothing to be dynamic based on the rank autocorrelation to reduce inertia.** — High autocorrelation indicates the factor is too slow. Reducing the EMA window improves signal reactivity to cross-sectional alpha shifts.

