# Factor `7d10c2f1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28b9b256`; explore=`a0226e20`; inspirations=`1535268c`, `646ea0ab`

## Why this mutation
The current signal has high turnover and low persistence, leading to high transaction costs and suboptimal risk-adjusted performance. By introducing exponential smoothing to the volume-weighted trend and incorporating a cross-sectional liquidity-adjusted impact, we aim to stabilize the ranking and reduce churn while maintaining market-neutral sensitivity.

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=1.3). The 40d EMA smoothing is insufficient for the desired low-turnover profile. Increase EMA window to 60-100d to improve persistence.
- Signal turnover is 43.0, causing a 0.107 regularizer penalty. The factor is too active. Shift from raw RANK to a slower, decay-based ranking or increase the smoothing factor significantly.
- Introduce a volume-based regime filter (e.g., TS_MEAN(volume) relative to 60d average) instead of pure GK volatility to better distinguish between liquidity-driven and noise-driven volatility.

## Concrete changes from the parent
1. **Extended the signal decay horizon by increasing the EMA window from 40 to 90 bars.** — This increases signal persistence and directly addresses the high turnover and fast decay reported in the metrics, reducing the turnover regularizer penalty.
2. **Replaced the Garman-Klass volatility gate with a volume-based turnover regime filter.** — By filtering signals using the relative liquidity of the asset (current vs 60d mean volume), we isolate genuine liquidity-driven price moves from noise, improving the rank-correlation stability.

