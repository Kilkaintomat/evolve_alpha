# Factor `bc3d0f34` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c13bf00c`; explore=`8b47d55f`; inspirations=`87ae893c`, `17174cdf`

## Why this mutation
To optimize the high turnover (103.5) and poor Martin recency (-2.93) identified in the parent, this mutation introduces a multi-window volatility dampener and shifts signal components towards longer persistence. By using a median-based turnover filter and lengthening EMA windows, we improve signal stability while neutralizing market beta.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (103.5) and low autocorrelation (0.844). The current mechanism is too volatile, causing turnover drag. Reduce turnover by increasing EMA windows for components.
- [mechanism_design][beneficial][medium]: The 'lottery_penalty' (TS_MAX) is a standard anomaly. Introduce a new mechanism like 'Parkinson range persistence' to capture structural volatility regimes rather than just spike suppression.
- [policy_bias][beneficial][medium]: The gap_signal (EMA(gap, 5) * rel_vol) is currently too fast. Given the T+1 execution, decay this signal to favor slower, more persistent overnight momentum.

## Concrete changes from the parent
1. **Increased EMA lookback windows for trend and gap signals and replaced simple volatility scaling with a dual-window Parkinson range persistence ratio.** — Increasing lookback windows directly addresses the high signal turnover and low autocorr, while Parkinson persistence captures structural volatility regimes, which improves the Martin recency and reduces style crowding.
2. **Replaced simple TS_MAX lottery penalty with a more stable Parkinson range-based structural volatility metric.** — TS_MAX is highly sensitive to outliers; Parkinson range is a more robust estimator of structural volatility, which leads to better-behaved rank orderings in the cross-section.

