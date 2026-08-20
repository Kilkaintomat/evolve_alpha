# Factor `ef6ad6ff` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1b718871`; explore=`2af1e80a`; inspirations=`db9e0467`, `5918b46f`

## Why this mutation
The factor currently suffers from high turnover and excessive smoothing (15d EMA). By removing the EMA lag, adopting a more responsive Parkinson-range volatility adjustment, and utilizing a faster beta estimation, we improve signal freshness and tail-risk management.

## Insights used
- High factor_autocorr_raw (0.963) and signal_turnover_ann (46.3) indicate excessive smoothing. The 15d EMA in RANK causes significant lag; reduce or remove EMA smoothing to improve ic_decay_horizon.
- Negative martin_recency (-1.052) suggests poor tail-risk management in recent performance. Incorporate a volatility-adjustment based on Parkinson Range (High-Low) instead of just close-to-close returns.

## Concrete changes from the parent
1. **Removed 15d EMA lag from the final signal construction.** — Smoothing via EMA causes lagging signals that degrade the signal-to-noise ratio in fast regimes; removing it improves rank responsiveness and IC decay horizon.
2. **Replaced simple return-based volatility scaling with Parkinson-range volatility (High/Low).** — Parkinson range captures intraday price extremes more effectively than close-to-close returns, providing a more robust risk-adjustment to improve tail-risk management (Martin ratio).
3. **Shortened beta estimation window from 63d to 20d.** — Long beta windows fail to capture rapid shifts in market sensitivity; a 20d window ensures the residual is more reflective of current market-neutral alpha.

