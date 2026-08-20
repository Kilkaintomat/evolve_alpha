# Factor `919584c1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9da8676b`; explore=`a79c0ce2`; inspirations=`2f52a0ce`, `6d7a8606`

## Why this mutation
I am extending the microstructure signal with an overnight gap term to capture persistent inefficiencies and increasing the DECAYLINEAR window to 60 days to reduce high turnover. This hybrid approach preserves the effective Parkinson-volatility-penalized price-divergence mechanism while addressing the turnover and IC-decay weaknesses identified in the lineage.

## Insights used
- The signal currently uses divergence from VWAP (reversal). However, rank_icir_recency is 1.08 while rank_ic is 0.007. Introduce a term capturing long-term price trend residual to improve cross-sectional rank IC.
- Signal turnover is 61.0, far above the target of ~10 for low-churn factors. Increase the DECAYLINEAR window from 20 to 60-120 to reduce turnover costs and improve fitness.
- The divergence signal (c-vwap) is strictly intraday. Combine it with an overnight gap term (close_prev - open) to capture microstructure inefficiencies that persist into the next trading session.

## Concrete changes from the parent
1. **Integrated overnight gap term (open - previous_close) normalized by rolling volatility to complement the intraday VWAP divergence signal.** — Combining overnight microstructure information with intraday price pressure captures a wider range of inefficient price movements, improving information richness for the ranking.
2. **Increased DECAYLINEAR smoothing window from 20 to 60 bars and reduced the ZSCORE influence on the volatility penalty.** — A longer smoothing window directly targets excessive signal turnover (observed at 61.0), while adjusting the volatility penalty allows the signal to maintain more variance and potentially higher Rank IC.

