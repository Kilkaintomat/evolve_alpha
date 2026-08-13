# Factor `60712d3f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f128b542`; explore=`dbb000af`; inspirations=`fcc75cf5`, `ff1b2fa1`

## Why this mutation
This mutation preserves the microstructure VWAP-spread mechanism while introducing a macro-trend filter and a more robust liquidity normalization. By replacing static windows with a decay-based approach and adding a macro-tilt, we aim to stabilize the ranking and reduce the style correlation observed in recent generations.

## Insights used
- Introduce a macro-conditioned tilt using 'usdrub' or 'brent' changes.
- The signal decay horizon is too short (1.2 bars), leading to excessive turnover (68.2) and high costs. Increase the DECAYLINEAR window from 20 to 60-120 to reduce churn and improve RankICIR.
- Amihud normalization by (val + 1e-12) is unstable. Use TS_MEAN(ret.abs()) / TS_MEAN(val) to achieve a more robust liquidity proxy, reducing noise in the denominator.

## Concrete changes from the parent
1. **Implemented a macro-trend filter by multiplying the signal with the sign of the 20-day USDRUB change.** — Integrating exogenous macro context captures directional regimes, helping to improve the residual returns (RankIC) which were weak in previous iterations.
2. **Replaced unstable static division for liquidity with a ratio of 20-day trailing averages.** — TS_MEAN smooths out daily spikes in turnover or volatility, leading to a more robust and less noisy estimate of liquidity, reducing the likelihood of extreme signal outliers.
3. **Increased signal smoothing window to 90 days using DECAYLINEAR.** — Higher smoothing reduces signal churn and turnover costs, which is critical to improve the RankICIR and reduce the penalty from the turnover regularizer.

