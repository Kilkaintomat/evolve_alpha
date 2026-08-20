# Factor `a75ac8e9` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`342dcb53`; explore=`41c1405e`; inspirations=`3f6bbff0`, `74d25d46`

## Why this mutation
I am synthesizing the robust residual-momentum framework from Parent 1 with the microstructural liquidity-sensitivity insights of Parent 2. By replacing the high-churn volume-flow mechanism with a volatility-normalized, liquidity-conditioned alpha, I aim to stabilize the signal and improve its recency-weighted fitness.

## Insights used
- [strategy_mutation][beneficial][high]: Style_max_corr (0.814) is high, indicating significant overlap with standard momentum. Replace the SIGNEDPOWER(resid_ret, 0.5) residual momentum with a rank-based distance to the 252-day high.
- [mechanism_mutation][beneficial][high]: The 20-day volume-weighted return signal is style-correlated. Switch from volume-price flow signals (GTJA #84) to liquidity-risk premiums like Amihud illiquidity or turnover-volatility interactions to reduce style_max_corr.
- [strategy_mutation][fragile][high]: The negative martin_recency (-2.553) indicates inconsistent performance across sub-windows. Integrate a regime-aware switch using USDRUB or brent trends to condition factor weights by macro regime.

## Concrete changes from the parent
1. **Replaced residual momentum with a distance-to-rolling-high trend metric and integrated a macro-conditioned multiplier.** — Distance to high captures structural trend strength rather than short-term beta-residual return, reducing correlation with standard momentum. Macro conditioning (USDRUB) helps stabilize performance in regimes that historically penalized momentum-only models.
2. **Integrated a dynamic liquidity-volatility interaction using Amihud illiquidity and Parkinson-range volatility.** — Replacing flow-based signals with liquidity risk premiums improves execution feasibility and reduces style-crowding, moving away from high-churn signals that rely on simple volume direction.

