# Factor `1437b029` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fcb96177`; explore=`9ac4fd89`; inspirations=`b452be60`, `963d7276`

## Why this mutation
I am shifting the mechanism from momentum-heavy residual returns to a microstructure-focused alpha that exploits overnight/intraday information diffusion and Amihud-based liquidity divergence. By replacing the brittle binary macro-regime trigger with a continuous USDRUB trend-strength scaling and doubling down on short-term gap signals, I aim to lower style correlation and reduce reliance on saturated momentum signals.

## Insights used
- strategy_mutation
- turnover_optimization
- new_mechanism

## Concrete changes from the parent
1. **Replaced the binary USDRUB regime trigger with a continuous USDRUB trend-strength scaler.** — Binary regimes create sharp, disruptive rank shifts that increase turnover and reduce performance stability; continuous scaling allows for smoother, more nuanced adaptation to macro environments.
2. **Introduced an overnight/intraday gap signal mechanism to capture information diffusion.** — Overnight price gaps are structurally distinct from daily momentum and provide an orthogonal source of alpha, addressing the 'momentum clone' issue identified in the lineage.
3. **Increased the smoothing horizon for final signal construction using a longer DECAYLINEAR window.** — High signal turnover was a major performance drag; increasing the decay window stabilizes the factor ranking and reduces the turnover regularizer penalty.

