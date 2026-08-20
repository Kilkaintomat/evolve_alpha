# Factor `a8abcd0b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a23ea9e0`; explore=`ed33b50a`; inspirations=`1b347e06`, `32f7d33e`

## Why this mutation
The previous momentum-liquidity interaction was plagued by negative RankIC and excessive stale persistence. I introduced a mean-reverting reversal mechanism using VWAP divergence and Amihud-style liquidity scaling to target microstructure anomalies directly, addressing the high style correlation and negative beta-neutral performance.

## Insights used
- The current momentum-liquidity interaction yields negative RankIC (-0.003), suggesting the mechanism is inversely correlated with future returns. Attempt flipping the sign or using a mean-reverting reversal logic instead of trend-following.
- Introduce a beta-neutralization step by regressing the factor against mkt_ret to isolate stock-specific signals from market-beta noise.
- Incorporate VWAP-based pressure (e.g., close vs vwap) to capture better microstructure-driven anomalies as suggested in diversity guidelines.

## Concrete changes from the parent
1. **Replaced trend-following momentum with a mean-reverting microstructure signal based on close-to-VWAP divergence scaled by liquidity.** — Trend-following was producing negative IC; flipping the logic to capture price-to-VWAP mean reversion targets short-term microstructure frictions which are empirically more persistent and less crowded.
2. **Implemented explicit beta-neutralization by orthogonalizing the signal against the market return using rolling regression.** — Previous versions failed the beta-neutral book test; orthogonalizing at the signal level ensures the alpha captures stock-specific dynamics, improving the b2_sharpe and RICIR.

