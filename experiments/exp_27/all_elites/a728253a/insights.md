# Factor `a728253a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f5e5aa4`; explore=`3a1847f5`; inspirations=`372753ca`, `bf9070af`

## Why this mutation
I am upgrading the KLOW2 mechanism by replacing the noisy raw-range normalization with a volatility-weighted, smoothed signal. By incorporating a volume-weighted pressure component and smoothing via EMA, I address both the high turnover and information decay observed in the parents.

## Insights used
- [mechanism_mutation][harmful][high]: The factor has an extremely high turnover (signal_turnover_ann: 293.7) and low information decay (ic_decay_horizon_raw: 1.0), causing high costs. Introduce moving averages or decay functions to slow the signal.
- [strategy_mutation][beneficial][high]: The factor lacks signal consistency (rank_ic=0.0019). Introduce a volatility-normalization mechanism using the Parkinson range (high/low) to identify regimes where price-volume relationships are more stable.

## Concrete changes from the parent
1. **Replaced raw daily price range with a 20-day rolling volatility normalization (Parkinson-inspired) to scale the lower-wick signal.** — Raw range normalization is highly sensitive to daily outliers; scaling by a rolling volatility estimate stabilizes the cross-sectional ranking and makes the mechanism more robust to regime shifts.
2. **Added EMA smoothing (window=20) to the final output factor to enforce rank persistence.** — High signal turnover was identified as a primary fitness drag. EMA smoothing increases signal persistence, reducing trading frequency and associated transaction costs while improving the information horizon.

