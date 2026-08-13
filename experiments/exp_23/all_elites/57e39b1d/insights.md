# Factor `57e39b1d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1701fb4e`; explore=`258e9d43`; inspirations=`b93973d2`, `4bfed465`

## Why this mutation
The factor currently suffers from high turnover and inconsistent recent performance. I am addressing these by incorporating a BRENT-trend regime filter to stabilize performance during macro volatility and introducing a short-term reversal component to diversify the momentum-heavy signal.

## Insights used
- strategy_mutation
- mechanism_design
- parameter_tuning

## Concrete changes from the parent
1. **Introduce a regime-switching macro filter based on Brent oil price trends to zero out signals during unstable periods.** — High volatility in macro indicators like Brent often precedes poor performance in residual momentum factors. Filtering signals using a macro trend allows the alpha to remain active only in stable regimes, directly addressing the negative Martin recency.
2. **Add a short-term 5-day reversal component to the ensemble.** — Diversifying away from pure momentum into mean-reversion helps reduce style correlation and captures the microstructure friction that often benefits from short-term reversals.

