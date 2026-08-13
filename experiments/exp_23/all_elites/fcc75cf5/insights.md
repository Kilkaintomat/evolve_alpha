# Factor `fcc75cf5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d7e9a87`; explore=`511177cb`; inspirations=`09fdd0f5`, `6e4625ec`

## Why this mutation
I am combining the liquidity-confirmed price-range oscillator mechanism with an overnight gap component to capture short-term microstructure noise, which was identified as a key missing component for robustness. By using a relative volume-weighted signal dampened by volatility scaling, I aim to address both the high drawdown and the negative Martin recency observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]: Combine the directional count with an overnight gap component (open/close ratio) to capture short-term microstructure noise not currently exploited by the 60-day trend.
- [risk_management][fragile][high]: The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- [strategy_mutation][beneficial][medium]: Strengthen this by using a log-transform or rank-based volume ratio to reduce sensitivity to extreme volume outliers.

## Concrete changes from the parent
1. **Integrated an overnight gap component (open/close ratio) into the price oscillator, and applied rank-based volume scaling to reduce sensitivity.** — Overnight gaps capture microstructure information that daily trends miss, and rank-scaling volume prevents dominant liquid names from skewing the cross-sectional signal.
2. **Added a volatility scaling term by dividing the final signal by a 20-day rolling standard deviation of daily total returns.** — Volatility scaling is a structural defense against tail risk, directly addressing the high MDD noted in parent performance metrics.

