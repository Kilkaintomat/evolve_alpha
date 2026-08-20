# Factor `1814ddad` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19fc8e7b`; explore=`532ee20e`; inspirations=`1be18579`, `ebd98fa4`

## Why this mutation
The factor is currently over-smoothed, resulting in stale signals and high autocorrelation. I will reduce the temporal smoothing window and introduce an intraday microstructure anomaly (open-close gap) combined with an abnormal volume liquidity filter to improve responsiveness and RankICIR performance.

## Insights used
- Factor is overly smooth (autocorr 0.997), leading to stale signals. Reduce EMA window from 120 to 20-40 to capture fresher microstructure dynamics and improve RankICIR.
- Add an 'overnight vs intraday' component (open/close gap vs overnight return) to capture microstructure anomalies, as the current model ignores gap behavior.
- Current flow conviction uses ret-volume correlation; replace with 'abnormal volume' (current volume / 20-day mean) to better isolate liquidity shocks rather than just price-volume beta.

## Concrete changes from the parent
1. **Reduced temporal smoothing window and introduced microstructure anomaly gates.** — Decreasing the EMA window from 120 to 30 bars directly addresses the persistent high signal autocorrelation (0.997). Combining this with an open-close gap component captures intraday price exhaustion, which is a known anomaly in MOEX liquid names.
2. **Transitioned from simple correlation to abnormal volume-based liquidity intensity.** — Replacing simple return-volume correlation with abnormal volume (current volume relative to 20-day mean) isolates liquidity shocks. This is more effective at identifying institutional rebalancing than raw price-volume correlation, which often suffers from high noise.

