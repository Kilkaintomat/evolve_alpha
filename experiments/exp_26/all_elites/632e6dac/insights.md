# Factor `632e6dac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e21a63bf`; explore=`892fab0c`; inspirations=`31e8b761`, `0527f453`

## Why this mutation
This model addresses turnover and style crowding by replacing simple momentum with a liquidity-aware, volatility-normalized residual factor. It incorporates USDRUB macro-conditioning to provide a regime-sensitive gate, aiming to improve Martin ratio consistency while reducing reliance on momentum-style clones.

## Insights used
- Current signal turnover is too high (48.2) compared to the target (<10), driving a 0.12 turnover tax. Increase smoothing windows in SCALE components to stabilize rank autocorrelation.
- The strategy lacks macro-conditioning. Multiply the final factor by the sign of the recent 20-day trend of USDRUB to capture regime-specific performance shifts.
- The Martin ratio is negative (-1.698), indicating inconsistent performance. Add a volatility-normalizing layer or a penalty for high-drawdown periods such as trailing 252-day volatility scaling.

## Concrete changes from the parent
1. **Integrated an Amihud-inspired liquidity-adjusted momentum core and applied a USDRUB macro-regime gate.** — Replacing pure price momentum with a liquidity-weighted residual return reduces the factor's sensitivity to volume-starved noise, while the macro-gate anchors performance to broader market regimes.
2. **Replaced SCALE with ZSCORE and increased smoothing windows for both components.** — ZSCORE provides superior cross-sectional normalization compared to SCALE, and longer smoothing windows directly combat the excessive turnover observed in parent factors.

