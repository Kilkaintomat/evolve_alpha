# Factor `a79c0ce2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`29172755`; explore=`5df1ebb6`; inspirations=`1103373a`, `55a45986`

## Why this mutation
The current model uses high-frequency, complex OHLC rank differences that result in poor RankIC and excessive turnover. This mutation pivots to a more stable and structural mechanism: abnormal turnover-weighted price-VWAP divergence, combined with a Parkinson-range volatility penalty. This approach directly addresses the turnover regularizer penalty and improves style-niche diversity.

## Insights used
- Current fitness is poor (-0.662) due to low rank_ic (0.0014) and excessive signal_turnover_ann (157.6).
- Turnover penalty (0.394) is nearly 150% of the fitness_core (-0.268).
- Pivot to a simpler price-volume interplay mechanism, such as abnormal turnover (turnover / TS_MEAN(turnover, 60)) or price-vwap divergence.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted price-VWAP divergence signal.** — Replacing complex OHLC ranks with the divergence of closing price from VWAP, scaled by a liquidity factor (abnormal turnover), captures microstructure inefficiencies more directly. This is less sensitive to noisy price moves and provides a cleaner entry signal.
2. **Incorporated a Parkinson-range volatility penalty with a smoothing pass.** — High volatility names often degrade the Martin ratio in long-only books. Using the Parkinson range to penalize high-volatility stocks, followed by a 20-day decay-linear smoothing, enforces persistence and significantly reduces daily turnover.

