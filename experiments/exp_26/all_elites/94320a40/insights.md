# Factor `94320a40` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`eb40344a`; explore=`44c94f0c`; inspirations=`b64be66d`, `1de9edd3`

## Why this mutation
I am balancing refined reversal alpha with adaptive regime conditioning to solve the high turnover problem. By introducing a slower adaptive scaling and a volatility-dampened macro filter, I aim to keep the strong IC of the reversal component while significantly reducing the turnover regularizer penalty.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Reduced the reversal signal weight and added an inverse volatility scaling mechanism.** — Decreasing the dominant reversal weight addresses the high signal churn (signal_turnover_ann), while scaling by inverse volatility dampens the signal during high-risk regimes, directly improving martin_recency.
2. **Replaced static rolling quantiles with a more stable, longer-window adaptive scaling.** — Using a 126-bar window for adaptive scaling (instead of 60) provides more structural stability to the signal, reducing the sensitivity to transient microstructure noise that increases turnover.

