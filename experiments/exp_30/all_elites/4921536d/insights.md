# Factor `4921536d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`e01d99ff`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
I am introducing a liquidity-conditioned reversal mechanism that replaces the previous high-turnover residual momentum. By using an Amihud-style liquidity friction measure interacting with price-range volatility, I aim to lower style correlation with simple momentum while maintaining the beneficial beta-neutral properties of the parent.

## Insights used
- [strategy_mutation][beneficial][high]: The current mechanism is a residual momentum variant. Introduce an Amihud liquidity measure to shift the alpha from momentum to a liquidity-risk premia, lowering style_max_corr.
- [turnover_optimization][fragile][high]: The signal turnover is 406.4, resulting in a heavy regularizer penalty of 1.016. Need to increase signal persistence to reduce execution churn.

## Concrete changes from the parent
1. **Implemented an interaction between Amihud-style illiquidity and Parkinson-range volatility.** — Standard momentum captures trend, but liquidity-risk premia (Amihud) combined with volatility captures microstructure friction, which is less crowded and more robust.
2. **Replaced simple 60-bar TS_MEAN with a DECAYLINEAR(..., 60) smoother.** — DECAYLINEAR places more weight on recent information while maintaining a long memory, which improves signal persistence and helps reduce annual signal turnover.

