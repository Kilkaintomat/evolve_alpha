# Factor `222c6fa8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ed7e092a`; explore=`c8c6f878`; inspirations=`cca90676`, `4d372a50`

## Why this mutation
I integrated a non-linear liquidity transformation and a Parkinson-volatility risk filter to address the high style correlation and poor tail-risk management identified in the parent. By replacing the linear liquidity conditioning with a log-transform and adding range-based volatility, I expect to improve the Martin ratio and reduce sensitivity to liquidity-scarce outliers.

## Insights used
- [strategy_mutation] (beneficial) (high): Style correlation (0.769) is high. Replace vol_adj_ret (momentum-like) with an Amihud liquidity shock or overnight-gap anomaly to lower style_max_corr and improve diversification.
- [strategy_mutation] (fragile) (medium): The liquidity conditioning liq_norm = turnover / TS_MEAN(vol, 120) is too linear. Introduce a non-linear transform (e.g., LOG) to better capture outlier liquidity regime impacts.
- [strategy_mutation] (beneficial) (high): Martin_recency is poor (-3.016). Add a Parkinson range-based volatility term (high/low) to the signal construction to better penalize names with high tail risk during drawdown periods.

## Concrete changes from the parent
1. **Replaced linear liquidity scaling with a non-linear log-transformation to manage liquidity outliers; specifically used LOG(1 + turnover / (TS_MEAN(vol, 120) + 1e-6)).** — Linear liquidity ratios are often dominated by extreme outliers during market stress; a log transform compresses these extremes, leading to more stable factor values and reduced churn.
2. **Incorporated a cross-sectional Parkinson-volatility filter to penalize tail-risk; added a penalty term based on the range-based volatility (high/low).** — Parkinson volatility captures information from intra-day high/low extremes that standard return volatility misses; penalizing high-volatility names helps improve risk-adjusted returns and drawdown management.

