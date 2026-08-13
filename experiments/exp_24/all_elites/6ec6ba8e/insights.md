# Factor `6ec6ba8e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d662eb15`; explore=`b08b95a3`; inspirations=`0195e4f0`, `26767fd3`

## Why this mutation
The current signal has excessive turnover, as noted in the insights, and relies on a rigid 180-day decay. I am introducing a more responsive regime-switching mechanism and reducing the signal decay window to improve responsiveness while actively decorrelating from raw momentum through an idiosyncratic return tilt.

## Insights used
- [turnover_regularization][harmful][high]
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Reduced the smoothing decay window and sharpened the regime mask.** — Decreased the 180-day DECAYLINEAR component to 90 days to increase signal responsiveness and reduced signal turnover, while increasing the tanh gain from 4.0 to 6.0 to sharpen regime-based risk management.
2. **Added idiosyncratic return tilt.** — Incorporated a 252-day beta-residual return to decorrelate the signal from broad market momentum, leveraging the beneficial strategy mutation insight.

