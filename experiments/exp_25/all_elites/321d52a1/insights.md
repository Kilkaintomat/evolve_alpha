# Factor `321d52a1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96d1b1f2`; explore=`14f190f5`; inspirations=`5eafd652`, `83a02c97`

## Why this mutation
The factor incorporates macro-regime conditioning by multiplying microstructure signals with the recent trend of USDRUB to break style correlation, while switching to a shorter 10-bar DECAYLINEAR smoothing to improve responsiveness and agility. This addresses the high style correlation and excessive inertia noted in the lineage while introducing a new exogenous alpha source.

## Insights used
- The factor relies on ZSCORE(volume). Volume often has non-linear effects; replace ZSCORE with a ranked transformation or log-normalized volume to mitigate outlier dominance in the cross-section.
- Introduce a macro-conditioned tilt by multiplying the signal by the recent trend of USDRUB or Brent.
- Factor autocorrelation is 0.99, indicating extremely slow signal evolution, contributing to excessive inertia. Reduce the DECAYLINEAR window from 30 to 5-10 to increase agility and better capture short-term microstructure alpha.

## Concrete changes from the parent
1. **Integrated a macro-conditioned tilt by multiplying the microstructure signal with the rolling direction (sign of 20-day trend) of the USDRUB exchange rate.** — Incorporating exogenous context helps differentiate the factor from canonical style anchors, reducing style_max_corr and improving beta-residual performance in the MOEX market.
2. **Replaced ZSCORE(volume) with RANK(volume) and reduced the DECAYLINEAR smoothing window from 30 to 10 bars.** — RANK is more robust to volume outliers than ZSCORE, and shortening the smoothing window increases signal agility to better capture transient microstructure alpha, addressing the 'rigid' inertia.

