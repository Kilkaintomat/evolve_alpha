# Factor `4746946d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`c0574e5b`; inspirations=`f409f5c4`, `0e908435`

## Why this mutation
The mutation shifts from pure 20-bar price momentum to a liquidity-aware, beta-neutralized, microstructure-focused mechanism. By incorporating intraday volume-weighted price deviations and overnight gap reversals, we address the turnover and beta-sensitivity issues identified in Parent 1 while maintaining structural stability.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_bottleneck

## Concrete changes from the parent
1. **Beta-neutralization of the price series using 250-bar rolling OLS regression.** — This directly addresses the negative B2 net_pnl by removing market-wide beta exposure, ensuring the signal captures stock-specific idiosyncratic alpha.
2. **Introduction of volume-weighted relative price deviation and overnight gap reversal components.** — Diversifies the signal beyond simple momentum, using microstructure anomalies to lower style correlation and reduce churn.
3. **Smoothing of signals via 50-bar EMA to reduce high turnover regularizers.** — Replacing brittle conditional logic with smoothed continuous signals reduces rank volatility, leading to a lower turnover regularizer and better RankIC stability.

