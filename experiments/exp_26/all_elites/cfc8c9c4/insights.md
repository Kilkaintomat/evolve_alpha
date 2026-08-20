# Factor `cfc8c9c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`609673b6`; explore=`b3408238`; inspirations=`3f84371b`, `b488b70b`

## Why this mutation
The current factor suffers from high style correlation (0.933) and excessive autocorrelation (0.995). I am introducing a cross-sectional lead-lag mechanism that captures liquidity-driven price discovery while replacing the broad, correlated trend components with a more responsive intraday pressure metric and a volatility-term structure filter to improve Martin recency.

## Insights used
- [style_diversification][harmful][high]: Style_max_corr=0.933 indicates high overlap with existing momentum factors. Mutation should replace seasonality/trend components with microstructure dynamics like intraday volume-weighted pressure or Amihud liquidity shock metrics.
- [turnover_optimization][rigid][medium]: Factor_autocorr_raw=0.995 is extremely high, causing excessive signal turnover (17.9). Reduce 20-day EMA smoothing or increase decay windows to lower trade costs and improve net fitness.
- [risk_management][fragile][high]: Martin_recency is -2.31, indicating poor consistency in recent regimes. Include a volatility-term structure component or a rolling Sharpe-based filter to exclude names entering high-drawdown phases.

## Concrete changes from the parent
1. **Replaced the seasonality-based trend anchor with an intraday volume-weighted price drift metric.** — Moving away from cyclical seasonality reduces the high style correlation with existing momentum factors; volume-weighted drift captures genuine institutional liquidity-driven price discovery.
2. **Introduced a volatility term structure filter comparing 10-day vs 60-day Parkinson range.** — This identifies regime-specific volatility spikes, helping to exclude names entering high-drawdown phases, directly addressing the poor Martin recency score.
3. **Reduced EMA smoothing window from 20 to 12 days.** — This increases signal responsiveness without re-introducing the extreme high-frequency churn, balancing the turnover penalty against the need for better recent-regime capture.

