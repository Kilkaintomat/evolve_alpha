# Factor `7a138a45` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3f82ccbd`; explore=`f2cb7e3e`

## Why this mutation
To avoid the style-clone traps identified in the lineage, I am replacing the standard volatility/reversal signals with a microstructure-based mechanism: the deviation of daily price from the volume-weighted average price (VWAP) relative to historical volatility. This captures intraday liquidity pressure, a distinct and underexplored anomaly that shifts the factor away from saturated price-momentum families.

## Insights used
- mechanism_innovation
- feature_engineering

## Concrete changes from the parent
1. **Implemented a microstructure-based alpha factor using the price deviation from VWAP, scaled by the Parkinson range volatility to normalize for regime-dependent noise.** — By using (close - vwap) / (high - low), we identify mean-reversion tendencies driven by intraday liquidity exhaustion or accumulation. Normalizing by the Parkinson range ensures the factor remains sensitive to volatility regimes without being dominated by absolute price moves.
2. **Introduced an exponential moving average (EMA) decay on the signal to reduce noise and lower signal turnover.** — High autocorrelation and excessive turnover in parent factors were identified as weaknesses. EMA smoothing creates a more persistent signal, improving the rank-ICIR by reducing transaction-cost-inducing churn.

