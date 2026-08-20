# Factor `4c2a085a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`db959d79`; explore=`255b6b5d`; inspirations=`62a1979f`, `85a00c77`

## Why this mutation
The current signal suffers from high turnover and poor consistency (martin_recency -3.398). By replacing simple momentum with a volatility-scaled, liquidity-adjusted microstructure signal, we address the turnover regularizer and improve the long-short capture of residual alpha.

## Insights used
- The signal turnover (30.1) is high relative to the slow rank autocorrelation (0.95), suggesting inefficient smoothing.
- The gap signal uses vol-relative scaling. Incorporate overnight vs intraday return decomposition to separate gaps driven by market-wide moves from stock-specific idiosyncratic information.
- ZSCORE(RANK(x)) is used, effectively normalizing the signal. Given high turnover, consider using a non-linear transform (e.g., SIGNEDPOWER) to amplify the tails of the signal before final ranking.

## Concrete changes from the parent
1. **Introduced volatility-scaled return decomposition using 60-day Parkinson volatility as a filter for overnight vs intraday components.** — Separating overnight gaps from intraday VWAP pressure allows the factor to distinguish between information-driven price jumps and transitory liquidity imbalances, which stabilizes the signal in varying market regimes.
2. **Replaced simple ZSCORE-RANK normalization with a non-linear SIGNEDPOWER(x, 0.5) transformation.** — Applying a concave transformation to the composite signal prior to ranking amplifies the differentiation of the tails, which is crucial for the beta-neutral book's performance where both extremes contribute to PnL.
3. **Swapped DECAYLINEAR(45) for an EMA(30) with volatility-dependent lookback.** — A 30-day EMA provides faster adaptation to volatility regimes than a static linear decay, helping reduce signal turnover by avoiding extreme positions during periods of high price noise.

