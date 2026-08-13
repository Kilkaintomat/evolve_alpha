# Factor `a6b394ac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`628f8741`; explore=`52e38387`; inspirations=`6ec6ba8e`, `8f4fdf29`

## Why this mutation
This model addresses high turnover and poor beta-neutral performance by incorporating microstructure-aware liquidity signals and lengthening decay profiles to improve structural persistence. By combining price-based trend consistency with abnormal turnover, the factor now captures conviction-backed movements while dampening regime noise.

## Insights used
- High signal turnover (37.1) penalizes fitness. Current mechanism combines gap and trend with 240-day decay. Increasing decay window to 360+ or using adaptive decay could lower turnover and improve net fitness.
- The factor ignores volume-based anomalies. Incorporating 'turnover' (volume/shares outstanding) or 'vwap' deviation as a conditioning factor could capture microstructure alpha distinct from the current price-only logic.
- Negative b2_net_pnl (-0.13) indicates the beta-neutral book performs poorly compared to long-only performance. This suggests the alpha is heavily tilted toward long-only beta rather than stock-specific skill.

## Concrete changes from the parent
1. **Extended DECAYLINEAR windows for core signals (240 to 480 bars) to increase signal persistence.** — Longer decay windows reduce high-frequency churn and signal flicker, directly addressing the excessive turnover penalty which currently drags down net fitness.
2. **Introduced 'abnormal_turnover' (turnover / 60-day mean) into the signal synthesis.** — Integrating volume-based liquidity anomalies provides stock-specific skill that is less correlated with pure price-trend momentum, helping to improve beta-neutral book performance.
3. **Replaced simple EWMA regime mask with a more stable, slower-moving tanh-based volatility filter.** — Smoothing the regime conditioning reduces sensitivity to intraday price spikes, leading to more stable factor weights in varying market conditions.

