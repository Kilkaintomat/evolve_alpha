# Factor `94803f99` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`716cb3e1`; explore=`9f98c5bd`; inspirations=`79743b89`, `fff1818e`

## Why this mutation
I am applying a 'Guided Innovation' approach to optimize the high-turnover mechanism. By increasing the smoothing window for the trend and reversion components, the signal will become more persistent, directly addressing the turnover penalty (245.0) while leveraging the high-IC potential of the underlying gap/momentum logic.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (245) causes a heavy turnover regularizer penalty (0.612). The factor reacts too fast; increasing the EMA window for 'trend' and 'micro_reversion' will lower turnover and improve net fitness.
- [threshold_tuning][beneficial][medium]: The 'micro_reversion' (close/vwap) currently carries a -0.4 weight in raw_signal. Given the 4.0 bar IC decay, the reversion component is likely over-weighted, causing unnecessary churn. Reduce the weight to -0.2.

## Concrete changes from the parent
1. **Increased EMA/DECAY smoothing windows and recalibrated component weights to reduce signal noise and churn.** — High churn is the primary drag on fitness for this mechanism. Lengthening the observation window (from 80 to 120 days) and halving the weight of the short-term reversion component (from -0.4 to -0.2) forces the factor to prioritize higher-conviction, slower-moving institutional trends over noisy daily microstructure fluctuations.

