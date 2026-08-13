# Factor `63bde5f8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bff5c188`; explore=`2286e69f`; inspirations=`1a3ad880`, `03ef849f`

## Why this mutation
I am introducing a cross-sectional lead-lag component to capture MOEX-specific liquidity flow and transitioning to a more robust, thresholded regime filter to replace the overly-sensitive tanh dampener. These changes target the identified weaknesses in signal turnover and RankIC stability while preserving the proven idiosyncratic residual return mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional lead-lag factor by correlating stock returns with lagged IMOEX returns (mkt_ret.shift(1)).
- [policy_bias_optimization][fragile][medium]: The market regime mask ('regime_mask') uses tanh(score) of market volatility, which oscillates and increases turnover during volatile periods. Replace with a binary breakout or a thresholded indicator.
- [strategy_mutation][harmful][high]: The signal_turnover_ann is 34.1, much higher than the target <10. The decay windows (200/60) are insufficient to dampen daily noise. Increase decay windows or apply stronger rank-based smoothing.

## Concrete changes from the parent
1. **Implemented a cross-sectional lead-lag interaction by calculating the 60-day rolling correlation between individual security returns and lagged market returns.** — This captures the stale information or 'lead-lag' effect inherent in the MOEX liquidity profile, providing a more structural signal than simple momentum, which helps stabilize the factor's information horizon.
2. **Replaced the tanh-based regime dampener with a thresholded Boolean mask based on the 60/252-day market EMA spread.** — The tanh function was creating excessive signal oscillation in volatile regimes. A thresholded approach (e.g., using a step function or binary trigger) forces the signal to remain flat during uncertain periods, reducing turnover and improving RankIC consistency.
3. **Extended the DECAYLINEAR smoothing window to [300, 120] and applied a stronger RANK-based normalization to all input components.** — Longer decay windows and stricter normalization dampen high-frequency microstructure noise, which is essential for achieving the library-wide target of reducing signal turnover below 10x.

