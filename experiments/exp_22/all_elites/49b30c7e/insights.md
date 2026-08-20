# Factor `49b30c7e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0ec47482`; explore=`5f1fd159`; inspirations=`d9f9c6ef`, `e1cc9fd3`

## Why this mutation
The current alpha suffers from high turnover and inconsistent performance across time blocks. By increasing window lengths and integrating a macro-conditioning mechanism based on USDRUB trends, I aim to stabilize the signal and improve temporal consistency (marting_recency).

## Insights used
- turnover_optimization: High turnover (159.9) reduces fitness via penalty. Autocorrelation (0.682) is too low for a stable long-only book. Increase DECAYLINEAR lookbacks to 120-250 to favor slower, more persistent signals.
- new_mechanism: Add a macro-conditioning layer using USDRUB or brent trends. Multiplicative interaction of trend signal with a 20-day trend of USDRUB can capture regime-specific performance shifts currently missing from the alpha.
- volatility_dampener: vol_dampener uses a 20-day EMA of Parkinson range. This is too short, causing 'volatility-chasing' noise. Replace EMA(park, 20) with a 60-day or 120-day EMA to provide a more stable risk-control weight.

## Concrete changes from the parent
1. **Increased signal persistence by lengthening DECAYLINEAR and EMA lookback windows from 20-60d to 120-250d.** — Longer windows smooth out microstructure noise and reduce transaction costs, helping to lower the turnover penalty which is currently a drag on fitness.
2. **Added a macro-conditioning layer using the 20-day sign of USDRUB trends as a multiplicative factor.** — This introduces regime-awareness, potentially improving the consistency of performance across different market phases by scaling the conviction based on currency-linked macro pressures.
3. **Replaced short-term volatility dampeners with more robust 120d EMA range-based risk controls.** — Extending the risk-control time horizon prevents the model from reacting to transient volatility spikes, promoting a more stable long-only ranking.

