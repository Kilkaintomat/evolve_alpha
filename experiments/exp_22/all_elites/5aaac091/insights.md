# Factor `5aaac091` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b4a4e35f`; explore=`edcfa87a`; inspirations=`ce84ef55`, `6d024b73`

## Why this mutation
I am combining the liquidity-oriented price-channel signal with a multi-scale approach to reduce rigidity and a volatility-scaling term to manage tail risk. By adjusting the EMA window to 30 days and using multiple price-channel lookbacks, I aim to balance responsiveness with the high churn profile, aligning with turnover optimization insights.

## Insights used
- turnover_optimization
- threshold_tuning
- volatility_adjustment

## Concrete changes from the parent
1. **Multi-scale price channel integration.** — Average positions from 5, 12, and 21-day windows to capture regime diversity, reducing sensitivity to a single rigid lookback period.
2. **Volatility-scaled signal normalization.** — Dividing the raw signal by a 60-day volatility term (TS_STD) dampens the impact of volatile outliers, aiming to improve martin_recency/tail risk management.
3. **Increased EMA decay window for turnover reduction.** — Increasing the EMA decay from 10 to 30 days reduces signal churn, helping to lower the turnover regularizer drag on fitness.

