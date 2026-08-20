# Factor `985e63cd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`306d1667`; explore=`d01b05a3`; inspirations=`8d8c615c`, `07b329d7`

## Why this mutation
I am introducing a refined microstructure component (VWAP divergence) to reduce style correlation with momentum, while optimizing the turnover regularizer by adjusting the decay window to a more responsive 60-bar range. This balanced approach targets the identified 'style_max_corr' and 'factor_autocorr_raw' issues to improve consistency and fitness.

## Insights used
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Adjusted the signal smoothing decay window from 120 to 60 days to increase responsiveness and decrease autocorrelation.** — High factor autocorrelation was driving excessive turnover costs. Reducing the decay window allows the signal to capture regime shifts faster while maintaining sufficient trend persistence.
2. **Integrated a VWAP-to-close deviation component scaled by turnover as a microstructure alpha source.** — The current factor was too reliant on residual momentum. Including VWAP divergence introduces a price-volume interplay mechanism that acts as a style-diversifier, helping to lower the high style correlation with existing momentum strategies.

