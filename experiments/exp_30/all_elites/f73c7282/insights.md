# Factor `f73c7282` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`769bd7b3`; explore=`0ab675f1`; inspirations=`82579af3`, `5d94029f`

## Why this mutation
The previous price-only and noisy correlation-based factors suffered from extreme turnover and low signal persistence. By replacing them with a macro-conditioned liquidity-adjusted trend mechanism, we target persistent structural alpha while reducing the reliance on transient intraday microstructure noise.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_replacement][harmful][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Implemented a macro-conditioned liquidity factor using the correlation between stock returns and Brent crude oil price changes, smoothed over a longer horizon.** — Incorporating exogenous macro factors like Brent oil provides structural alpha that is less prone to the rapid decay of pure price-based microstructure signals, thereby lowering signal turnover.
2. **Replaced binary ranking with a continuous ZSCORE of the liquidity-adjusted trend to improve tail information.** — Continuous scoring allows for better differentiation between high-conviction and low-conviction names in the cross-section, improving the RankIC over binary 0/1 signals.

