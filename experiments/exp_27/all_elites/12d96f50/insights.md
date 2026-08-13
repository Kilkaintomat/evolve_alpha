# Factor `12d96f50` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`372753ca`; explore=`3a1847f5`; inspirations=`afa901a8`, `4a0a303e`

## Why this mutation
This mutation combines the structural resilience of Parent 1 with the liquidity-microstructure insights derived from Parent 2 and the provided insights. By replacing simple price-momentum with a liquidity-adjusted VWAP-price divergence and stabilizing it with range-based volatility normalization, we expect to reduce style crowding and lower turnover.

## Insights used
- The current MACD-style momentum on price returns is highly correlated with style anchors (style_max_corr=0.738). Replace with microstructure indicators like VWAP-price divergence to reduce style crowding.
- Factor autocorrelation (0.986) is too high, leading to excessive turnover (29.9). Use longer decay or lower-frequency smoothing (EMA instead of SMA) to lower churn.
- The factor relies solely on close price returns. Incorporate 'volume' or 'turnover' data to capture liquidity-based anomalies, which are currently underexplored in this program.

## Concrete changes from the parent
1. **Implemented a liquidity-aware VWAP-price divergence indicator, normalized by the Parkinson range (High/Low) to identify stable regimes.** — Moving away from simple price-based MACD to micro-structure measures (VWAP) helps differentiate the mechanism from standard momentum anchors, reducing style correlation while capturing liquidity-based price pressure.
2. **Applied EMA-based smoothing to the final signal, replacing SMA to enforce persistence.** — EMA provides a smoother decay characteristic than SMA, which helps reduce high-frequency churn and lowers the turnover penalty, thereby stabilizing the signal over time.

