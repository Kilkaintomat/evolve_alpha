# Factor `42188881` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f5e5aa4`; explore=`532ee20e`; inspirations=`19fc8e7b`, `4f692c89`

## Why this mutation
The previous mechanism was overly smooth (autocorr 0.997) and lacked responsiveness. I am introducing a more dynamic microstructure signal by combining abnormal volume (detecting liquidity shocks) with a shorter, more responsive smoothing window, and incorporating an overnight-intraday gap mechanism to capture microstructure anomalies as suggested by insights.

## Insights used
- [strategy_mutation][beneficial][high]: Factor is overly smooth (autocorr 0.997), leading to stale signals. Reduce EMA window from 120 to 20-40 to capture fresher microstructure dynamics and improve RankICIR.
- [mechanism_design][beneficial][medium]: Current flow conviction uses ret-volume correlation; replace with 'abnormal volume' (current volume / 20-day mean) to better isolate liquidity shocks rather than just price-volume beta.
- [strategy_mutation][beneficial][high]: Add an 'overnight vs intraday' component (open/close gap vs overnight return) to capture microstructure anomalies, as the current model ignores gap behavior.

## Concrete changes from the parent
1. **Replaced the static 120-bar EMA with a responsive 30-bar EMA to improve signal freshness and reduce stickiness.** — High autocorrelation (0.997) indicates stale signals that fail to capture current market dynamics; reducing the window length forces the model to track recent microstructure shifts.
2. **Implemented an 'abnormal volume' signal (Volume / 20-day mean) to isolate liquidity shocks.** — Abnormal volume effectively captures institutional participation spikes, which are more indicative of regime-changing flow than pure price-volume correlation.
3. **Added an 'overnight-intraday gap' component ((Open / Close_prev - 1) / Daily_Range).** — This component captures the microstructure anomaly of overnight information leakage vs. daily exhaustion, which was missing from the previous model.

