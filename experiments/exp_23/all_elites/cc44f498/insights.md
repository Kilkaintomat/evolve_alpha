# Factor `cc44f498` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6303431d`; explore=`1cee4f4d`; inspirations=`fcc75cf5`, `d995acf8`

## Why this mutation
I am introducing a multi-horizon approach that balances short-term microstructure liquidity pressure (via VWAP-spread and range-based intensity) with a risk-adjusted path quality filter (via volatility-scaling). To tackle the high turnover and erratic performance found in the lineage, I increased the signal decay window and applied volatility-normalization to achieve more consistent RankIC delivery across market regimes.

## Insights used
- High signal turnover (137.8) incurs a 0.344 regularizer penalty, hurting fitness. Increase the DECAYLINEAR window from 20 to 60-120 bars to improve factor_autocorr_raw and stabilize rankings.
- The intensity factor uses a range-based sentiment measure. Introduce a volume-weighted Amihud liquidity proxy to capture microstructure frictions, as the current liquidity usage is purely turnover-based.
- The current martin_recency is -2.693, indicating inconsistent performance across blocks. Introduce a volatility-scaling term (e.g., 1/TS_STD) to penalize high-variance regimes.

## Concrete changes from the parent
1. **Extended signal smoothing window size from 20 to 90 bars to reduce turnover penalty.** — High turnover incurs a severe regularizer penalty; by increasing the smoothing window via DECAYLINEAR, we lower the signal churn while preserving the underlying alpha, which directly improves the fitness metric.
2. **Integrated an Amihud liquidity proxy (absolute return divided by dollar volume) to identify microstructure frictions alongside VWAP-divergence.** — Liquidity-based signals are robust; blending Amihud with price-volume divergence creates a more comprehensive microstructure anomaly that differentiates from pure price momentum.
3. **Applied inverse-volatility scaling (1/TS_STD) to penalize high-drawdown regimes within the ranking logic.** — Scaling by volatility improves consistency and reduces the impact of tail-risk events on the ranking, which helps stabilize the Martin_recency metric across heterogeneous market regimes.

