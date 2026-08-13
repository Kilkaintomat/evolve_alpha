# Factor `3377434e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bfab8f49`; explore=`fa895de6`; inspirations=`413b2e9d`, `e2d7764f`

## Why this mutation
I am introducing a liquidity-beta component (Amihud ratio) to address the lack of residual skill while refining the volatility normalization and signal smoothing windows to balance responsiveness with the turnover regularizer. By combining microstructure frictions with a more robust macro-trend gate, I aim to improve the RankIC while maintaining the low-churn characteristic of the successful parent.

## Insights used
- Current signal turnover (22.0) is too high for the regularizer; the 120-bar EMA is not aggressive enough at smoothing. Increase the smoothing span or incorporate a more persistent component.
- The overnight gap (o/prev_c - 1) is a strong component; consider normalizing it by the daily range (high/low - 1) to account for intraday volatility and prevent outlier dominance.
- Current residual IC is near zero (0.0002). Introduce a liquidity-beta component (e.g., Amihud ratio) to capture microstructure frictions, diversifying away from simple macro-trend momentum.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity factor to capture microstructure frictions, defined as the rolling mean of (abs_ret / value).** — Adding a liquidity-proxy helps diversify the signal beyond simple macro-momentum, which is necessary to capture independent alpha components that are currently near zero.
2. **Normalized the overnight gap by the daily high-low range to prevent outlier dominance.** — Scaling the overnight sentiment by the daily price range accounts for intraday volatility, making the signal more robust during volatile market sessions.
3. **Increased the smoothing span of the final EMA to 180 bars and anchored it with a rank-based correlation of returns and volume.** — Aggressive smoothing is required to reduce the turnover regularizer impact while maintaining the persistence of the underlying signal components; a 180-bar window provides a more stable ranking.

