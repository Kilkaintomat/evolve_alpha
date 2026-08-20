# Factor `f70baf12` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`732c2d24`; explore=`9058fe78`; inspirations=`970cf473`, `86cd254a`

## Why this mutation
I am introducing an Amihud liquidity measure to filter out costly names and replacing the 150-day EMA with a more responsive 90-day EMA to improve signal decay. These changes target the identified sluggishness and liquidity leakage in the parent, balancing turnover regularizer goals with needed responsiveness.

## Insights used
- The signal is too sluggish (factor_autocorr_raw=0.998) due to the 150-day EMA. The decay is captured too slowly, hurting Martin ratio. Reduce EMA window to 60-90 days to improve responsiveness.
- The factor currently ignores liquidity. Introduce an Amihud liquidity measure (daily return / value) and incorporate it into the raw_signal to avoid trading illiquid names that suffer from high execution costs.

## Concrete changes from the parent
1. **Implemented Amihud liquidity normalization by dividing absolute returns by trade value, then applying ZSCORE to create a liquidity-adjusted penalty factor.** — Incorporating liquidity data avoids overweighting names with high execution costs, which is crucial for improving net PnL in a long-only book.
2. **Reduced smoothing window of the final alpha assembly from 150-day EMA to 90-day EMA.** — This increases signal responsiveness and improves the decay horizon, addressing the observed sluggishness while maintaining a low-turnover profile.

