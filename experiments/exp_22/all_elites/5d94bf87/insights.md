# Factor `5d94bf87` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`22a1711b`; explore=`3031e11b`; inspirations=`06d3619c`, `8c3a7f3d`

## Why this mutation
I integrated a microstructure-based Parkinson range volatility to replace simple price volatility and introduced an overnight gap component to capture sentiment shifts. These changes address the high-turnover/low-Martin ratio weaknesses identified in the lineage by diversifying the signal sources beyond simple momentum.

## Insights used
- Integrate a microstructure proxy like the Parkinson range (high/low spread) to replace simple volatility.
- The model lacks an overnight gap component. Incorporate (open - prev_close)/prev_close as a separate factor to capture overnight sentiment.
- High signal turnover (99.0) penalizes fitness. The current factor uses 60-day momentum; replace it with a slower decay, e.g., 126-day, to reduce rank autocorrelation and turnover costs.

## Concrete changes from the parent
1. **Replaced standard return-based volatility with Parkinson volatility (high/low range).** — Parkinson range volatility is more robust to microstructure noise than simple daily returns; it provides a structural risk measure that improves signal quality during liquidity shocks.
2. **Incorporated overnight price gap signaling.** — Overnight price moves often reflect information diffusion not captured by intraday momentum. Including (open/prev_close - 1) adds a distinct sentiment component.
3. **Extended momentum lookback window to 126 days.** — Increasing the lookback reduces signal churn and rank autocorrelation, helping to manage the turnover-related regularizer penalty.

