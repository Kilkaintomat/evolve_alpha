# Factor `24897946` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3439c8da`; explore=`57160801`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
I am replacing the excessive turnover EMA(20) with a DECAYLINEAR(60) to enforce smoother, lower-churn signals, and adding a Parkinson range (High/Low) scaling to normalize by intraday volatility. These structural changes aim to address the high signal turnover and poor RankIC persistence noted in the lineage insights.

## Insights used
- The signal turnover is extremely high (841.4), destroying fitness. Replace the EMA(20) with a stronger low-pass filter or use DECAYLINEAR to enforce lower signal churn.
- The signal is too reactive. Incorporate a rolling Parkinson range (high/low) as a denominator to scale the signal by intraday volatility, reducing noise in the cross-section.

## Concrete changes from the parent
1. **Replaced EMA(20) with DECAYLINEAR(60) for signal smoothing.** — DECAYLINEAR provides a stronger low-pass filter compared to EMA(20), effectively reducing the high signal turnover (currently ~841) which was penalizing the fitness due to the 0.0025x annual turnover cost.
2. **Added Parkinson range volatility scaling.** — Scaling the signal by the Parkinson range (high/low) acts as an intraday volatility normalization, which reduces the impact of noisy price spikes and focuses the signal on high-conviction intraday moves.

