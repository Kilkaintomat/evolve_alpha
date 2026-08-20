# Factor `72ecccde` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7db9a610`; explore=`cb9f52e3`; inspirations=`126ee3a3`, `8246fa4c`

## Why this mutation
I am combining the microstructure-driven VWAP-deviation signal with an Amihud-based liquidity filter to address the identified turnover and style-correlation issues. By shortening the smoothing and mean-reversion windows while incorporating a volatility-weighted mechanism, I expect to improve sensitivity to recent regime shifts and reduce transaction-cost penalties.

## Insights used
- turnover_optimization: High factor_autocorr_raw (0.955) and signal_turnover_ann (49.3) incur heavy penalties. Reduce the EMA window size from 60 to 20-30 to allow faster adaptation while maintaining signal persistence.
- mechanism_diversification: The current mechanism is style-correlated (0.694). Incorporate an Amihud liquidity proxy (turnover/abs_ret) to explicitly target microstructure frictions rather than just price-volume pressure.
- threshold_tuning: The mean_rev component uses a 63-day window which adds excessive lag. Shorten the lookback window to 21 days for the cross-sectional mean reversion to boost RankICIR.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 60 to 20 days and mean-reversion lookback from 63 to 21 days.** — Shortening these windows increases signal sensitivity to recent microstructure alpha and reduces the lag that was causing excessive signal churn, directly addressing high turnover costs.
2. **Incorporated an Amihud-style liquidity weighting (volume / abs_ret) to adjust the VWAP-spread signal.** — This mechanism explicitly targets stocks with microstructure frictions and high price impact, moving the factor away from overly crowded momentum-style signals and increasing its unique alpha contribution.

