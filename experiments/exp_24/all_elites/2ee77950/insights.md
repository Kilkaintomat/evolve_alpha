# Factor `2ee77950` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`94989bd8`; explore=`3c394f58`; inspirations=`e241f6ae`, `d7ec2147`

## Why this mutation
The current model suffers from high turnover and poor tail-risk management, as reflected in the Martin ratio and signal_turnover_ann metrics. I will increase the smoothing window to 150 days to stabilize rankings and integrate a volatility-of-volatility penalty to explicitly penalize assets with unstable risk profiles.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (18.8 vs target <10) erodes fitness. Current DECAYLINEAR(60) is too responsive. Increase DECAYLINEAR to 120 or 150 to reduce churn and stabilize the ranking.
- [strategy_mutation][beneficial][high]: The Martin ratio is -1.55, indicating poor drawdown management. Introduce a 'volatility-of-volatility' or 'downside range-deviation' penalty into the raw_signal to improve tail-risk handling.

## Concrete changes from the parent
1. **Increased the primary DECAYLINEAR smoothing window from 60 to 150 days.** — This reduces high-frequency noise and stabilizes the ranking, which is expected to lower annual signal turnover and improve the net fitness score by reducing regularizer penalties.
2. **Introduced a volatility-of-volatility (vol_of_vol) penalty term in the raw signal construction.** — The current model lacks tail-risk awareness. By penalizing assets with high volatility-of-volatility (TS_STD of Parkinson range), we shift the ranking away from unstable names, improving drawdown management (Martin ratio).

