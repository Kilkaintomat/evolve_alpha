# Factor `6b335e01` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9541a28e`; explore=`2b547bd7`; inspirations=`ac2d905b`, `524e89a1`

## Why this mutation
I am combining the high-alpha potential of microstructure-based VWAP pressure (from strategy_mutation/niche_optimization) with the structural stability of EMA-weighted reversal signals (from turnover_regularization). By replacing the noisy additive price-delta mechanism with a liquidity-conditioned VWAP-close disparity, I expect to improve the information decay horizon and reduce redundant turnover, directly addressing the negative fitness and Martin ratio observed in the parent programs.

## Insights used
- mechanism_expansion
- turnover_regularization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced simple additive reversal with a liquidity-conditioned VWAP pressure signal.** — Simple price reversals suffer from noise and high turnover. Using the deviation of close from VWAP, scaled by turnover ratio, provides a more persistent microstructure-based anomaly that is less prone to random daily oscillations.
2. **Introduced decay-weighted EMA to dampen signal volatility.** — High turnover drives regularizer loss. EMA smoothing increases signal persistence (autocorrelation) and helps the factor survive execution lags without eroding the underlying alpha.

