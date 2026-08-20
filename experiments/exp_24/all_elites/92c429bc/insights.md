# Factor `92c429bc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`526c8d38`; explore=`b6f24fdf`; inspirations=`b965ddc5`, `545eb70b`

## Why this mutation
The existing factor suffers from excessive signal turnover and poor beta-neutral performance. This mutation introduces a non-linear liquidity scaling factor (Amihud) and boosts the overnight gap signal weight to capture intraday-decoupled alpha, balancing responsiveness with structural stability through modified exponential smoothing.

## Insights used
- strategy_mutation[harmful][high]: High turnover (52.7) is penalized, eroding fitness. The signal uses multiple rolling 60-day windows, causing excessive churn. Reduce window sensitivity by increasing DECAYLINEAR weights toward longer horizons or using EMA.
- policy_bias_optimization[beneficial][medium]: The factor relies on raw rank of Amihud. Given liquidity is a major factor, consider a non-linear transformation (e.g., negative exponential or power) to give stronger weight to the most liquid names.
- strategy_mutation[beneficial][medium]: The overnight_gap signal is small (0.15 weight). Since overnight returns often decouple from intraday, consider increasing its weight to explicitly capture the day-open anomaly independent of the daytime price-volume trend.

## Concrete changes from the parent
1. **Replaced the linear Amihud ranking with a non-linear negative exponential penalty; specifically `exp(-5 * RANK(amihud))`.** — Linear ranking treats all liquidity levels equally. Exponential transformation prioritizes the most liquid stocks, which helps reduce execution slippage and aligns with the observed need for better liquidity-risk management.
2. **Increased the weight of the overnight gap signal from 0.15 to 0.30 and consolidated smoothing into a single 120-day EMA.** — Overnight gaps often contain unique information not present in intraday trends. Increasing this weight captures this anomaly while the unified 120-day EMA reduces signal noise and rank autocorrelation.

