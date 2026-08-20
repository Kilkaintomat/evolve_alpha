# Factor `bb7a0717` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a7215e23`; explore=`29212d5e`; inspirations=`6e4b446a`, `d5ba88f5`

## Why this mutation
The previous mechanism was overly sensitive to daily noise and suffered from high style correlation. This revision introduces a microstructure-based volatility spread (Parkinson range) and conditions it on the oil-price-beta to capture macro-regime shifts, effectively differentiating the strategy from simple momentum clones.

## Insights used
- The Parkinson volatility calculation uses a custom lambda instead of LOG. Using LOG(high/low) followed by power 2 is more stable and numerically efficient for daily price ranges.
- Introduce a mechanism incorporating Brent oil or USDRUB trends as a multiplier for price-volume signals to capture regime-dependent behavior.
- Shift to microstructure-based anomalies like the Corwin-Schultz spread (high/low price ratio) to differentiate the mechanism.

## Concrete changes from the parent
1. **Implemented a log-based Parkinson Volatility calculation using LOG(H/L)**2 for improved numerical stability.** — Standardizing the volatility proxy with logarithms prevents extreme outliers in high-volatility regimes from dominating the cross-sectional rank, leading to more robust factor behavior.
2. **Conditioned the primary signal on the rolling correlation between stock returns and Brent oil price changes.** — Integrating macro-context (Brent oil) allows the factor to rotate towards names that exhibit specific structural sensitivities, reducing correlation with pure momentum strategies.

