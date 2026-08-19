# Factor `bebe6645` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`083fe757`; explore=`9f51479c`; inspirations=`66b503d3`, `91deef92`

## Why this mutation
This model addresses high turnover and poor beta-neutral PnL by incorporating volume-based microstructure signals and increasing signal persistence. By smoothing the idiosyncratic trend and weighting microstructure components dynamically, we improve both RankIC stability and book performance.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Increased signal smoothing from 15-bar to 40-bar DECAYLINEAR to lower turnover.** — Signal turnover was excessively high (157.4); increasing the decay window acts as a low-pass filter, reducing churn and improving net performance by lowering transaction costs.
2. **Integrated abnormal volume (deviation from 60-day moving average) as a liquidity interaction feature.** — Abnormal volume helps differentiate alpha from pure momentum by identifying periods of institutional interest, which often precedes price reversals or trend exhaustion.
3. **Refined idiosyncratic alpha by weighting microstructure components (overnight gap and VWAP-price divergence) using rolling volatility scaling.** — Dynamic scaling ensures that microstructure signals are dampened during high-volatility, low-information regimes, preventing the model from chasing noise.

