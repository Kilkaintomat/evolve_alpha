# Factor `05064a47` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`e01d99ff`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
The factor suffers from high turnover and style crowding due to its reliance on raw microstructure vol. I've introduced a liquidity-conditioned reversal mechanism by combining the Corwin-Schultz proxy with an Amihud-style liquidity weight, and applied a slower DECAYLINEAR to improve persistence and reduce the regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: Current spread proxy has a style_max_corr of 0.962, indicating a near-duplicate of existing volatility factors. The mechanism lacks independence.
- [turnover_optimization][fragile][high]: The signal turnover is 406.4, resulting in a heavy regularizer penalty of 1.016. Need to increase signal persistence to reduce execution churn.
- [mechanism_design][beneficial][medium]: Corwin-Schultz proxy is a static volatility measure. Integrate liquidity-conditioned dynamics, such as volume-weighted spread or the interaction with daily turnover, to distinguish from standard vol-reversal.

## Concrete changes from the parent
1. **Implemented liquidity-adjusted microstructure reversal; specifically, combined the Corwin-Schultz spread proxy with an inverse turnover weighting to bias the signal toward liquid stocks.** — By weighting the spread-based reversal by turnover, we ensure the signal reflects liquidity-driven price discovery rather than noise in illiquid names, which helps reduce style correlation.
2. **Transitioned from EMA(20) to DECAYLINEAR(60) for signal smoothing; increased the lookback window significantly.** — The 20-bar EMA was too responsive, driving high turnover. A 60-bar linear decay provides a more robust, persistent signal that lowers the turnover regularizer without losing the underlying reversal alpha.

