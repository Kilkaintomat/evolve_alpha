# Factor `badeb273` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0ddc23c3`; explore=`54000799`; inspirations=`828973d3`, `9525464b`

## Why this mutation
The parent factor demonstrates strong baseline performance, particularly in idiosyncratic alpha identification (b2_net_pnl, sharpe). Strategy focuses on refining the regime-adaptive tanh multiplier and lengthening the smoothing window to lower turnover and stabilize the rank-correlation in the recent regime.

## Insights used
- [strategy_mutation][beneficial][medium]
- [parameter_tuning][beneficial][high]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Reduced the tanh regime-filter multiplier from 50 to 15 to allow for more nuanced, continuous adjustments to market conditions.** — High tanh multipliers induce near-binary signal switches which increase turnover and volatility; a lower multiplier provides a smoother transition during shifting market regimes.
2. **Extended DECAYLINEAR smoothing window to 120 bars, up from 80.** — Increased lookback depth significantly lowers signal turnover, aligning closer to the <10x target and reducing the turnover regularizer penalty which currently hinders fitness.
3. **Shortened the abnormal_vol and CS_spread lookback windows to 40 days.** — Aligns the signal's microstructure component speed with its ~15-day decay horizon, preventing the lag inherent in 60-day windows from masking short-term alpha opportunities.

