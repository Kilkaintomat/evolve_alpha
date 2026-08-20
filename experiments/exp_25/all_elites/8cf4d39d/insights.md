# Factor `8cf4d39d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`31091869`; explore=`14f190f5`; inspirations=`96d1b1f2`, `39ca3e48`

## Why this mutation
The current factor suffers from extreme style correlation (0.969) and high turnover regularizer penalties. I am replacing the redundant Amihud/gap/pressure stack with a robust macro-conditional microstructure signal (Relative Volume-Price Pressure) and pruning the smoothing window to maximize signal agility and capture transient microstructure alpha.

## Insights used
- The current factor is too similar to canonical style anchors (style_max_corr=0.969).
- Factor autocorrelation is 0.99, indicating extremely slow signal evolution, contributing to excessive inertia.
- Introduce a macro-conditioned tilt by multiplying the signal by the recent trend of USDRUB or Brent.

## Concrete changes from the parent
1. **Replaced consolidated microstructure components with a macro-tilted Relative Volume-Price Pressure factor.** — By multiplying volume-weighted VWAP divergence with the trend of USDRUB, we create a regime-aware signal that avoids the style-cloning of traditional momentum/reversal factors, theoretically improving diversity and beta-neutral performance.
2. **Reduced DECAYLINEAR smoothing window to 8 bars.** — High autocorrelation (0.99) suggests the signal is too sluggish. Reducing the window promotes agility and real-time capture of microstructure friction, which should lower the signal turnover over time.

