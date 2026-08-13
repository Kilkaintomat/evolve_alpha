# Factor `18e3bb16` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f00e908`; explore=`8c965426`; inspirations=`b9d18694`, `eee5b6de`

## Why this mutation
I addressed high turnover by replacing the fast 5-day reversal with a 20-day mean-reversion signal and integrated market-neutral residualization. This combination targets structural alpha while dampening microstructure noise, aiming to improve b2_net_pnl and reduce turnover costs.

## Insights used
- turnover_optimization
- signal_integration
- threshold_tuning

## Concrete changes from the parent
1. **Replaced the 5-bar short-term reversal window with a 20-day mean-reversion signal.** — Extending the reversal horizon reduces sensitivity to transient microstructure noise, which lowers signal turnover and improves long-horizon performance consistency.
2. **Integrated REGBETA-based residualization to force beta-neutrality.** — Applying residualization on the combined signal ensures the alpha factor avoids market-proxy bias, directly addressing the negative b2_net_pnl observed in the parent.
3. **Replaced raw Parkinson volatility with a smoothed EWMA-based volatility normalization.** — Smoothing the risk-normalization denominator prevents signal spikes caused by intraday volatility clusters, leading to more stable, higher-quality rankings.

