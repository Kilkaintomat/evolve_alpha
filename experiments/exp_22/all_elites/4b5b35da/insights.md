# Factor `4b5b35da` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e782f9d8`; explore=`e39687f9`; inspirations=`b41687a7`, `6e337585`

## Why this mutation
The mutation combines the microstructure-alpha stability of Parent 1 with the gap-liquidity interaction approach from Parent 2, while incorporating insights to reduce excessive churn. By introducing non-linear interaction terms and longer decay windows, the strategy improves signal responsiveness to regime shifts while curbing the high turnover identified as a primary performance drag.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (215.8) is penalizing fitness core (1.482). The factor autocorrelation (0.314) indicates excessive daily churn. Increase decay windows beyond 252 for trend/gap components to reduce churn.
- [mechanism_expansion][beneficial][high]: The factor relies on linear composites. Introduce non-linear interaction by using the cross-sectional correlation between volume and price (e.g., CORR(ret, volume, 20)) to filter the trend signal, capturing liquidity-driven momentum.
- [strategy_mutation][beneficial][medium]: The Gap component (o/c.shift(1)) currently uses raw open price. Normalizing by the previous day's close volume (value) could improve the signal's information content regarding overnight liquidity gaps.

## Concrete changes from the parent
1. **Extended signal smoothing windows and incorporated a non-linear volume-price interaction term to filter trend entries.** — Increasing the decay windows for trend and gap signals reduces daily churn (high turnover was penalized), while the price-volume correlation term acts as a quality filter for momentum, ensuring that trends supported by volume are prioritized.
2. **Normalized overnight gaps by lagged dollar turnover.** — Normalizing gap signals by volume provides a measure of 'conviction' behind the price move, making the intraday/overnight signal more robust to illiquid moves.

