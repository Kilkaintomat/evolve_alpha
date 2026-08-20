# Factor `3db72cb8` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f8689dbe`; explore=`c58c09e3`; inspirations=`7dd1a8e7`, `d5842fac`

## Why this mutation
Increased the structural stability of the signal by extending momentum decay and smoothing microstructure inputs. These changes target the high turnover (171.3) and low autocorr (0.537) identified as harmful, while leveraging the effective Parkinson vol-regime normalization.

## Insights used
- strategy_mutation
- parameter_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Increased decay windows for both momentum and liquidity signals to reduce signal churn; extended DECAYLINEAR(momentum) from 90 to 252 and liquidity shock windows from 5/60 to 20/120.** — High turnover and low autocorrelation demonstrate that the previous short-term windows were reacting to noise; lengthening the windows forces the factor to capture persistent structural trends rather than intraday anomalies.
2. **Replaced the aggressive sigmoid liquidity filter with a more stable, broad-coverage rank-based filter using a lower-frequency median turnover constraint.** — The previous sigmoid filter, while improving coverage, created instability in the ranking; a lower-frequency filter maintains meaningful cross-sectional participation without inducing excessive turnover.

