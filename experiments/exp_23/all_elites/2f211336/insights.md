# Factor `2f211336` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cdfeadf9`; explore=`05b7d4eb`; inspirations=`55b0ac6f`, `21ad211f`

## Why this mutation
The refined strategy addresses the inertia problem by reducing the smoothing window and introducing an overnight macro-conditioned liquidity gate, thus balancing responsiveness with signal persistence. These changes aim to improve the RankIC decay horizon and reduce style crowding by shifting from redundant spread proxies to more robust volume-price divergence signals.

## Insights used
- High factor_autocorr_raw (0.975) and signal_turnover_ann (35.0) indicate excessive inertia preventing agile response. Mutation should introduce a faster decay or a non-linear sensitivity to short-term liquidity shocks.
- The negative weight on spread_proxy (-0.25 * RANK) contributes to style crowding (style_max_corr 0.837). Replace this with a direct volume-price divergence interaction to reduce style overlap and improve Sharpe.
- Incorporate a 'low-volatility' anomaly by adding a negative rank of the 20-day rolling OHLC range (Parkinson vol) to shift the portfolio toward stable, high-quality names.

## Concrete changes from the parent
1. **Adjusted the final signal smoothing from 21-bar DECAYLINEAR to a 12-bar window to reduce signal latency and improve turnover responsiveness.** — High autocorrelation indicated the signal was too slow; reducing the window brings the alpha capture more in line with the observed 11.1-bar decay horizon.
2. **Replaced the spread_proxy with a robust volume-price divergence signal calculated as a median-based Z-score of returns divided by volume flow.** — Reduces style correlation with standard microstructure signals while better capturing liquidity-driven price pressure.
3. **Added a low-volatility component calculated as the negative rank of the 20-day Parkinson range.** — Consistent with low-volatility anomalies, this shifts the portfolio toward stability and improves the risk-adjusted return profile.

