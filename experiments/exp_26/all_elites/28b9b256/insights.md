# Factor `28b9b256` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`da23dc52`; explore=`01f41464`; inspirations=`41b2adb7`, `a6e03cea`

## Why this mutation
The signal decay is too fast (1.9) due to high-frequency noise from the spread. By increasing the smoothing window to 40 and introducing GARMAN-KLASS volatility to dampen regimes of high noise, we expect to significantly improve both the information horizon and the risk-adjusted return (Sharpe/Calmar).

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=1.9), likely due to high-frequency spread noise. Increase the EMA window from 10 to 40+ to capture persistent liquidity anomalies.
- The factor ignores volatility term structure. Include Parkinson range (high/low) or GARMAN-KLASS volatility as a conditioning factor to filter out high-noise, low-alpha regime periods.

## Concrete changes from the parent
1. **Increased signal smoothing window and introduced volatility-based regime gating.** — Increasing the EMA window from 10 to 40 reduces sensitivity to short-term noise and lowers turnover. Integrating a Garman-Klass volatility filter provides a structural way to dampen signals during high-noise, low-alpha periods, improving overall Sharpe.

