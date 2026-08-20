# Factor `e94f2eb3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91914eac`; explore=`536697fa`; inspirations=`f7fa82e9`, `67dcd87e`

## Why this mutation
The program suffers from extreme signal stagnation and sluggishness due to an overly long EMA window and missing cross-sectional robust scaling. By replacing static offsets with cross-sectional ZSCOREs and reducing the smoothing window, the mechanism will react more quickly to microstructure signals while maintaining relative ranking stability.

## Insights used
- Factor turnover is high (28.2 vs 10 target), leading to a 0.07 turnover penalty. Excessive churn indicates the 60-day EMA smoothing is insufficient. Increase EMA window to 120-180 days.
- The Parkinson-Amihud vol_scaler is likely over-penalizing liquid names, leading to unstable rankings. Replace the static 1e-9 offsets with more robust adaptive scaling (e.g., cross-sectional ZSCORE).
- The EMA(60) smoothing is the primary cause of signal stagnation. Reduce the smoothing window to 5-10 bars to allow faster reaction to market microstructure signals.

## Concrete changes from the parent
1. **Replaced static constant offsets in volatility and liquidity scaling with cross-sectional ZSCORE normalization.** — Static offsets assume a constant scale for prices and volumes, which fails as market regimes shift. ZSCOREs ensure that signals are scaled relative to the current cross-section, preventing over-penalization of liquid names and making the factor more robust across varying volatility environments.
2. **Reduced the EMA smoothing window from 60 to 10 bars.** — Aggressive smoothing was identified as a primary cause of signal stagnation and high rank-autocorrelation. Reducing the window allows the factor to capture transient microstructure anomalies faster, improving responsiveness without necessarily inducing excessive churn if the component signals are themselves robust.

