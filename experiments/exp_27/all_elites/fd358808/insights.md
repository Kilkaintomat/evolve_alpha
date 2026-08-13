# Factor `fd358808` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`988014af`; explore=`99d3fc93`; inspirations=`598c0f6a`, `919ad5bf`

## Why this mutation
The previous mechanism exhibited high turnover due to short smoothing windows and noisy volatility-normalized signals. I introduced an asymmetric overnight gap reversal anomaly combined with a dynamic volume-scaling volatility filter to prioritize structural pockets of mispricing over intraday noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated an asymmetric overnight gap reversal signal.** — Overnight gaps often represent overreactions to news that reverse as liquidity stabilizes. This exploits the directional bias of price action, moving away from symmetric wick-based indicators that proved too noisy.
2. **Implemented dynamic volume-median scaling for Parkinson volatility.** — Standard Parkinson normalization was too static. Scaling by the ratio of current to median volume dampens signal spikes during liquidity crunches, protecting the turnover regularizer.

