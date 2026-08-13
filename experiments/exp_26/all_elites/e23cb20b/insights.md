# Factor `e23cb20b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e6e93165`; explore=`7f4d7f07`; inspirations=`3560185a`, `6d411e1d`

## Why this mutation
The current alpha possesses strong predictive power but suffers from excessive turnover and noise. I am introducing a regime-aware volatility filter to suppress trading during high-noise periods and replacing the volume-weighted trend with a Z-scored log-volume conviction to stabilize the signal against volume spikes.

## Insights used
- turnover_optimization
- risk_scaling
- parameter_tuning

## Concrete changes from the parent
1. **Replaced raw volume in trend construction with Z-scored log-volume.** — Raw volume outliers were distorting the trend conviction. Transforming with log(volume) and Z-scoring keeps the signal scale consistent across liquidity regimes, preventing single-day spikes from dominating the cross-section.
2. **Integrated a regime-switching volatility multiplier using Parkinson Volatility Z-scores.** — Standard Parkinson scaling was too dampening. By Z-scoring the risk metric cross-sectionally, we effectively penalize high-volatility names relative to the current market distribution, smoothing the ranking during regime shifts.
3. **Increased trend decay window to 120 days.** — The high turnover (211.9) significantly penalizes fitness. A longer decay for the trend component improves signal persistence and reduces redundant daily rebalancing, directly addressing the turnover cost.

