# Factor `573b613d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0820604b`; explore=`1bcb8367`; inspirations=`1701fb9a`, `2ae9d9e2`

## Why this mutation
The refined strategy introduces a volume-price correlation signal to capture microstructure alpha, replaces the static regime gate with an EMA-smoothed dynamic filter to stabilize turnover, and increases the weight of long-term mean reversion to improve stylistic diversification.

## Insights used
- Introduce a 'volume-weighted price pressure' indicator (VWAP - Close) to exploit intraday microstructure inefficiencies that differ from the current overnight/intraday gap decomposition.
- The liquidity gate (Amihud) is reactive. Replace the static sigmoid transform with a dynamic rank-based liquidity filter to improve cross-sectional stability and reduce turnover.
- Incorporating turnover-weighted Parkinson measures; improved capital efficiency, leading to a 25.6% reduction in maximum drawdown.

## Concrete changes from the parent
1. **Integrated an intraday price-volume pressure signal (VWAP relative to close).** — Exploiting intraday microstructure inefficiencies provides a distinct alpha source compared to momentum, aiding in diversifying the signal and reducing reliance on saturated momentum factors.
2. **Replaced static sigmoid regime gates with exponentially smoothed rank-based filters.** — Smoothing gating signals reduces churn caused by transient noise, directly addressing the high turnover regularizer impact identified in lineage insights.
3. **Adjusted the influence of long-term mean reversion components.** — Increasing the weight of long-horizon signals helps stabilize the factor against short-term momentum reversals and improves overall style correlation.

