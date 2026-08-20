# Factor `49b71f9c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b7e49934`; explore=`a6f8eff0`; inspirations=`b452be60`, `40f9c22a`

## Why this mutation
This mutation preserves the structural strengths of the existing residual-trend and volume-concentration mechanism while introducing a volatility-of-volatility (vol-of-vol) dampener to punish erratic price behavior. By reducing the signal smoothing window to 5 days, we address the turnover regularizer penalty while maintaining responsiveness, directly targeting the high signal_turnover_ann observed in the lineaged parent.

## Insights used
- [threshold_tuning][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced signal smoothing window in DECAYLINEAR from 10 to 5 bars.** — High turnover metrics suggested that the previous smoothing window was inducing excessive signal lag, leading to lower-than-optimal sensitivity; 5 bars balances recency with sufficient signal stability.
2. **Introduced a volatility-of-volatility (vol-of-vol) scaling factor using the standard deviation of the Parkinson range.** — Punishing stocks with high volatility-of-volatility improves risk-adjusted tail signal quality by filtering out erratic intra-day price swings, directly addressing the poor martin_recency performance in the parent lineage.
3. **Expanded the volume concentration (vol_conc) lookback from 20 to 63 days.** — Short-term volume signals are prone to high-frequency noise; a 63-day lookback captures more robust liquidity trends that persist over a quarterly investment horizon.

