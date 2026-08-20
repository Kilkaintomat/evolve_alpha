# Factor `cd11ea1a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2d19a4d`; explore=`653ae519`; inspirations=`d01b05a3`, `05fdec37`

## Why this mutation
The current factor suffers from high signal turnover (134.6) and noise in the VWAP-momentum interaction. By reducing the momentum decay window to a more moderate 120 days and replacing the raw vwap_signal with a volume-weighted liquidity-normalized divergence, we stabilize the ranking while improving sensitivity to microstructure alpha.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (134.6) significantly penalizes fitness
- [policy_bias_optimization][beneficial][medium]: The momentum component uses a 252-day DECAYLINEAR window. Given the high ic_decay_horizon (40), the long-term trend weight is likely too heavy and stale.
- [strategy_mutation][beneficial][high]: Introduce a liquidity-adjusted cross-sectional filter using turnover history.

## Concrete changes from the parent
1. **Shortened the DECAYLINEAR momentum window from 252 to 120 days to improve signal responsiveness and decay horizon alignment.** — Long-term momentum windows often suffer from staleness in volatile markets. Shortening the window reduces the lag in trend identification, which historically improves RankIC and reduces the reliance on stale price information.
2. **Replaced additive vwap_signal with a volume-weighted liquidity interaction: vwap_div * (val / val.rolling(60).median()).** — This targets microstructure friction directly by scaling mean-reversion signals by relative liquidity, reducing signal noise during low-volume periods where VWAP divergence is less reliable.

