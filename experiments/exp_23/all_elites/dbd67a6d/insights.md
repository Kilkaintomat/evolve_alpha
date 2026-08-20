# Factor `dbd67a6d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cd11ea1a`; explore=`5c6bfd11`; inspirations=`0090882b`, `4f6a1cd3`

## Why this mutation
I am combining the microstructure-liquidity mechanism of Parent 2 with aggressive churn reduction to address the turnover penalty. By smoothing the combined signal and using more stable rank-based interaction, I aim to improve the Martin ratio and restore Sharpe while maintaining the unique alpha source.

## Insights used
- High signal turnover (269.5) dominates the fitness penalty (0.674). Incorporate stronger smoothing like TS_MEAN or longer DECAYLINEAR windows on the combined raw_signal to improve rank autocorrelation (0.144) and reduce churn.
- The negative Martin ratio (-3.663) suggests poor performance in recent blocks despite decent PnL. Rebalance the momentum horizon blend; currently 60/250, try shorter, more reactive horizons (e.g., 20/60) to improve recent tail-risk capture.
- Integrate a 'mean reversion to VWAP' component: return - (close/vwap - 1.0) with a shorter horizon. This captures transient intraday overreactions not fully addressed by the existing price_imb measure.

## Concrete changes from the parent
1. **Implemented a dual-EMA smoothing mechanism on the composite signal to reduce turnover.** — High turnover was the largest fitness drag. EMA smoothing creates a persistent rank profile, reducing daily churn while preserving the underlying signal direction.
2. **Rebalanced the residual momentum horizon to a 20/60-day blend.** — Shorter-term momentum horizons capture transient regime shifts more effectively than the original 60/250-day mix, aiming to improve the recent-block Martin ratio.
3. **Added a transient intraday mean-reversion component (close/vwap - 1).** — This component captures short-term price overreactions against the VWAP, diversifying the alpha beyond pure microstructure spreads and liquidity shocks.

