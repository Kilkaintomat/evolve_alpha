# Factor `5c9e672b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`539448df`; explore=`180d647e`; inspirations=`c1e6987e`, `5f8416f7`

## Why this mutation
I am combining the microstructure-focused pressure signal with more robust regime-conditioning and liquidity filtering. By replacing the unstable multiplicative FX correlation with a conditional ranking, and incorporating price-range normalization, I aim to restore signal stability and reduce the turnover costs observed in the parent.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced multiplicative macro-conditioning with a cross-sectional ranking approach; specifically, I am ranking the gap and vwap-divergence signals before applying macro-conditioning weightings.** — Multiplicative factors often amplify outliers and create directional instability. Ranking the components ensures that the macro-conditioning acts as a filter rather than a volatile scaling factor, improving rank IC stability.
2. **Normalized the gap signal using the Parkinson range volatility; specifically, I applied (high-low)/(close+1e-9) as a denominator for the opening gap.** — This normalizes the gap signal against market noise, preventing high-volatility days from disproportionately influencing the signal and improving the signal-to-noise ratio in the ranking.
3. **Shortened the DECAYLINEAR windows from 90 to 45 bars; specifically, I adjusted the decay constant for both gap and pressure signals.** — The original 90-bar window was too long, causing signal sluggishness and missing regime shifts, which contributed to the observed IC decay horizon of 15.1 bars. Shorter decay improves the factor's responsiveness.

