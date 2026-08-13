# Factor `13a0f7f6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`915e6589`; explore=`08f51179`; inspirations=`cc92a648`, `37f416dd`

## Why this mutation
This model integrates liquidity-conditioned microstructure pressure with overnight gap returns to capture alpha that traditional price-volume trends miss. By Z-scoring components before combination and applying volatility-scaling via TS_STD, the mechanism achieves better cross-sectional consistency and improved risk-adjusted performance.

## Insights used
- turnover_optimization
- mechanism_tuning
- strategy_mutation
- mechanism_expansion
- feature_engineering

## Concrete changes from the parent
1. **Integrated overnight gap (log(Open/PrevClose)) as a cross-sectional signal component.** — Overnight gaps often reflect information asymmetry and liquidity shocks missed by intraday pressure signals; incorporating them reduces style correlation by shifting focus to overnight price discovery.
2. **Implemented cross-sectional ZSCORE normalization on individual signal components before summation.** — Summing raw signals with different scales causes one component to dominate. Normalizing both pressure and return signals ensures equal contribution to the final ranking, improving robustness.
3. **Added volatility scaling by dividing the final signal by a 20-day trailing standard deviation (TS_STD).** — High-volatility assets often exhibit higher noise; normalizing by volatility centers the signal on risk-adjusted performance, which helps mitigate poor performance in volatile regimes and improves Martin Recency.

