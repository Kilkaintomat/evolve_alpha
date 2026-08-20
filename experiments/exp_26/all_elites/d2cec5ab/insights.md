# Factor `d2cec5ab` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f7a6fb16`; explore=`1af7adb1`; inspirations=`3549d991`, `26a44490`

## Why this mutation
The previous momentum/exponentiation mechanisms were highly volatile and redundant with existing style factors. This new factor moves to a microstructure-based approach by modeling the relationship between intraday price range (Parkinson vol) and liquidity (turnover), creating a stable mean-reversion signal that is less prone to the high turnover churn observe in previous generations.

## Insights used
- [mechanism_innovation]
- [strategy_mutation]
- [mechanism_design]

## Concrete changes from the parent
1. **Introduced a microstructure-based quality factor using Parkinson range volatility divided by abnormal turnover.** — Standard momentum is saturated and noisy. Combining range-based volatility with liquidity metrics captures price-volume divergence, providing a signal that is structurally distinct from the over-represented linear trend factors.
2. **Applied an EMA smoother to the factor output.** — High turnover was a significant issue in the parent factors. Smoothing the signal reduces churn, lowering the turnover regularizer and improving the net PnL of the beta-neutral book.

