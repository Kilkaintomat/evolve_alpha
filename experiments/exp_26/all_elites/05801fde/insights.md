# Factor `05801fde` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`98ea55f3`; inspirations=`0e39c4f6`, `c3dd2a89`

## Why this mutation
The current factor suffers from high turnover and noise resulting from over-smoothing and noisy volatility gating. I am introducing a more robust liquidity-conditioned regime filter and replacing the volatile daily rebalancing with a decay-weighted momentum signal to improve signal stability and alpha persistence.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_smoothing][harmful][high]
- [policy_bias_optimization][beneficial][high]

## Concrete changes from the parent
1. **Replaced the high-latency 252-day EMA with a moderate 40-day DECAYLINEAR to improve signal sensitivity while maintaining stability.** — The 252-day EMA was causing significant information lag and underperformance, while 40-day decay allows for better capture of recent return regimes without excessive churn.
2. **Implemented a liquidity-gated regime switch using the inverse of a 20-day median Amihud ratio.** — This filters for names with more stable execution costs, reducing noise from illiquid assets that negatively impacted the long-only book fitness.
3. **Integrated a non-linear volatility gate using TS_RANK on 20-day market volatility.** — Replacing arbitrary clipping with a rank-based volatility threshold ensures consistent signal scaling regardless of the historical market volatility environment.

