# Factor `ff89b096` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b49ef61`; explore=`19db83bc`; inspirations=`bb9e9dde`, `e8f33d81`

## Why this mutation
Used Parent 2's successful structural foundation while incorporating a new 'abnormal turnover' mechanism and sigmoid path-quality scaling to replace the noisy linear division. These changes diversify the factor away from simple price-based mean reversion and reduce volatility-induced noise, targeting better risk-adjusted recent performance.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced linear range-vol divisor with a sigmoid-based penalty to bound the noise amplification in high-vol regimes.** — Linear division by volatility metrics often leads to extreme, noisy signal values when volatility is low. Sigmoid scaling ensures the penalty saturates, improving signal stability.
2. **Integrated an 'abnormal turnover' factor as the ratio of daily turnover to a 20-bar EMA, added to the liquidity friction model.** — Baseline liquidity friction captures slow microstructure changes, while abnormal turnover captures immediate liquidity shocks, effectively diversifying the source of alpha.
3. **Shortened the decay horizon of the EMA signal-smoothing component from 30 to 15 days.** — High autocorrelation and turnover costs in the parent suggest the signal was too slow; reducing the EMA window increases responsiveness without fully exhausting the alpha horizon.

