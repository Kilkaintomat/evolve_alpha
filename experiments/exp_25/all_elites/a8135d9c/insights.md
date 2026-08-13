# Factor `a8135d9c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`10409305`; explore=`718dc329`; inspirations=`2f52a0ce`, `c1e2d7ac`

## Why this mutation
The current signal suffers from high turnover and weak prediction due to a fast decay horizon. I am replacing the linear divergence interaction with a non-linear SIGNEDPOWER transformation and introducing a liquidity-based gate to suppress noise, while extending the smoothing horizon to improve information persistence.

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=2.9). Increase the EMA window or add a longer-term memory component to the divergence signal to capture more persistent liquidity trends.
- Annual turnover (37.6) is too high, leading to excessive transaction costs. Increase the EMA smoothing window beyond 60.
- Introduce a liquidity-conditioned gate using 'turnover' (volume/shares) to suppress signals during periods of extreme illiquidity.

## Concrete changes from the parent
1. **Replaced linear divergence interaction with SIGNEDPOWER and added a liquidity gate.** — Non-linear transformations like SIGNEDPOWER better capture the magnitude of microstructure anomalies, while scaling by turnover filters out low-liquidity noise that currently degrades selection PnL.
2. **Extended EMA smoothing window from 60 to 120 bars.** — Increasing the memory component of the signal reduces churn and lowers the turnover penalty, aligning the signal horizon with persistent alpha rather than short-lived idiosyncratic noise.

