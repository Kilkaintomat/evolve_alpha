# Factor `200b6ff5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17461277`; explore=`9c560247`; inspirations=`fcb96177`, `2b6cfe2b`

## Why this mutation
I addressed the high turnover and autocorrelation by replacing the fast-moving vwap_dev component with a more persistent cumulative liquidity-price interaction feature and extended the EMA lookback for momentum, while introducing a macro-regime dampener to improve sign consistency (Martin_recency).

## Insights used
- The signal has high turnover (99.8) and autocorrelation (0.876). The current composite signal is too fast-moving, leading to high transaction costs. Increase the EMA windows for trend components to reduce churn.
- The factor relies on redundant momentum (trend vs trend_strength). Consolidate these into a single residual momentum factor and reallocate weight to liquidity-based mechanisms like Amihud or Corwin-Schultz spread.
- Introduce a macro-conditional drift: multiply the residual momentum by the sign of USDRUB or Brent trailing 252-day trends to capture regime-sensitive momentum biases.

## Concrete changes from the parent
1. **Consolidated redundant momentum features into a single residual trend and increased the lookback window to 252 days to improve persistence.** — Reducing redundancy between similar momentum metrics simplifies the signal structure and longer windows lower turnover, addressing the high signal churn observed in lineage.
2. **Replaced short-term vwap_dev with a macro-conditional residual momentum component.** — Integrating USDRUB trend as a multiplier for residual momentum adds structural regime awareness, helping maintain sign consistency and improving the Martin_recency metric.
3. **Increased the weight of the liquidity-beta (liq_beta) mechanism.** — Shifting weight from noisy short-term price deviations toward established liquidity-risk interaction patterns improves the stability and informational content of the factor.

