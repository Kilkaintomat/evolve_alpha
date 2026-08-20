# Factor `278751a9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`55bc28fd`; explore=`2a91a6ad`; inspirations=`081dcb19`, `77157663`

## Why this mutation
The signal currently suffers from excessive turnover and penalty-inducing volatility in the turnover regularizer. By increasing the decay window and introducing a liquidity-regime filter, we stabilize the momentum component while preserving its profitable core, aimed at improving the ICIR and net PnL.

## Insights used
- strategy_mutation
- mechanism_discovery
- parameter_tuning

## Concrete changes from the parent
1. **Lengthened the signal persistence window by increasing the DECAYLINEAR period from 60 to 120 bars.** — High turnover (182.9) currently penalizes the fitness score via the turnover regularizer. Extending the decay window forces lower churn and captures more stable, multi-day trends, reducing the transaction cost drag.
2. **Introduced a non-linear Parkinson volatility gate using an exponential decay to suppress extreme high-volatility regimes.** — The linear Parkinson gate was insufficient for penalizing extreme volatility. A non-linear, aggressive gating mechanism improves tail-risk management and aligns with the need for better Martin recency ratios.
3. **Added a turnover-ratio based liquidity regime filter that scales the microstructure mean-reversion component.** — Microstructure signals are often liquidity-dependent. Dynamic scaling ensures that mean-reversion signals are only prioritized when liquidity supports efficient execution, reducing noise in lower-liquidity regimes.

