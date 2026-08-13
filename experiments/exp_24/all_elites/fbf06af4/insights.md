# Factor `fbf06af4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61c9ee8e`; explore=`0d6ac053`; inspirations=`bf364aff`, `3e9ffc0c`

## Why this mutation
I addressed the high turnover and lagging regime-responsiveness by replacing the 60-bar EMA with a dual-decay mechanism (120-bar for fundamental trend, 30-bar for microstructure) and shifting the volatility gating from a slow 252-bar window to a faster 40-bar Parkinson-range percentile, which better captures localized volatility spikes.

## Insights used
- High turnover (44.4) penalizes fitness. The current factor uses a 60-bar EMA, which is too responsive. Increase EMA window to 120-180 to reduce churn and stabilize the ranking.
- The vol_dampener uses a 252-day Parkinson rank. This is too slow for regime switching. Use a faster (20-60 day) window to capture localized volatility spikes more effectively.

## Concrete changes from the parent
1. **Implemented a dual-decay smoothing mechanism by splitting the alpha into a stable 120-bar EMA core and a responsive 30-bar EMA short-term component.** — This reduces annual turnover by relying on a longer decay for fundamental trends while preserving sensitivity to short-term microstructure shifts, effectively managing the turnover-accuracy trade-off.
2. **Replaced the 252-day fixed Parkinson rank volumetric gate with a rolling 40-bar dynamic percentile gate.** — This allows the regime-gating mechanism to adapt to market volatility shifts in real-time, effectively nullifying signals during localized 'volatility-of-volatility' clusters which often precede drawdown.

