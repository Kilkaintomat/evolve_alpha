# Factor `b5042fbc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5057e72c`; explore=`a1b6756c`; inspirations=`975c4f25`, `79e71138`

## Why this mutation
I integrated a liquidity-aware microstructure signal by combining Amihud sensitivity with abnormal volume, while applying aggressive EMA smoothing to satisfy liquidity constraints. This addresses the high-churn failure mode of the parent while retaining the mechanism of liquidity-risk premiums.

## Insights used
- The factor signal is too volatile (autocorr 0.575 / turnover 178.9). Introduce decay or increase smoothing windows on amihud_proxy to reduce churn and turnover costs.
- Current signal relies on return magnitude. Integrate cross-sectional volume residuals (volume relative to its own moving average) to improve differentiation of liquidity-based alpha.

## Concrete changes from the parent
1. **Replaced the raw Amihud proxy with an EMA-smoothed version combined with cross-sectional abnormal volume as a multiplier.** — High raw turnover was the primary fitness killer. By smoothing the liquidity risk signal and multiplying by relative volume (an abnormal volume proxy), we restrict the signal to stocks experiencing genuine liquidity shocks, reducing churn and improving signal stability.
2. **Increased smoothing windows from 20 to 60 days for Parkinson volatility and liquidity metrics.** — Short windows (20 days) were too sensitive to daily noise. Stretching to 60 days filters out transient volatility spikes that aren't persistent alpha contributors, aligning the model with the 126-bar block fitness evaluation.

