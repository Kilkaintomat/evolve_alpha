# Factor `02ea1c98` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0665c989`; explore=`cecffd26`; inspirations=`cad0125d`, `b74ae34d`

## Why this mutation
This mutation preserves the high-performing beta-residual mechanism while replacing the rigid, turnover-inducing Amihud filter with a smoother, log-scaled liquidity factor. By incorporating a macro-conditioned tilt towards Brent oil trends, we stabilize the signal across regimes and address the poor martin_recency observed in previous generations.

## Insights used
- Turnover is high (24.8) compared to the target (<10). The DECAYLINEAR smoothing (240/480 bars) is too reactive; introduce a longer-horizon trend component or increase the weight of the SMA.
- Martin_recency (-3.729) is poor, implying inconsistent performance across blocks. The strategy fails to maintain stable edge in different regimes; incorporate macro-conditioned tilts (USDRUB, Brent) to stabilize.
- Amihud liquidity filter is currently 1.0 - RANK(amihud). The inverse rank construction might be noisy. Experiment with logarithmic scaling of amihud before ranking to improve signal stability.

## Concrete changes from the parent
1. **Replaced the noisy linear Amihud filter with a log-normalized version to dampen extreme impact values.** — Logarithmic scaling of liquidity metrics compresses the impact of illiquid tail events, preventing them from dominating the ranking and reducing spurious turnover.
2. **Introduced a macro-regime tilt using Brent oil returns as a conditioning factor.** — Integrating exogenous macro data helps the model adjust to structural shifts in the MOEX market, improving consistency across regimes and boosting martin_recency.
3. **Increased the smoothing horizon via a longer-period DECAYLINEAR (360/720 bars).** — Longer smoothing windows force the strategy to prioritize persistent trends over transient noise, directly addressing high turnover and improving rank autocorrelation.

