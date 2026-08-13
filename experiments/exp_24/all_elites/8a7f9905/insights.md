# Factor `8a7f9905` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`69e21568`; explore=`dc9d57e6`; inspirations=`36fa4cd4`, `19db83bc`

## Why this mutation
The current factor suffers from extreme signal turnover (122.6) and high turnover penalty (0.306), despite having a decent Net PnL. I will consolidate the signal by extending the EMA smoothing windows to 200/60 and replacing the noisy gap signal with a more stable, volume-weighted momentum component to improve information horizon and reduce churn.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_exploration][beneficial][high]
- [policy_bias_optimization][harmful][medium]

## Concrete changes from the parent
1. **Increased EMA signal smoothing windows to 200 and 60 days to reduce turnover.** — High turnover (122.6) indicates the signal is too reactive; longer smoothing filters out transient microstructure noise and lowers the turnover penalty, improving overall fitness.
2. **Replaced the volatile open/close gap signal with a volume-weighted momentum component.** — The gap signal introduced significant noise. Volume-weighted momentum provides a more stable trend-following component that aligns better with current market dynamics.

