# Factor `781a1748` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`58ed755b`; explore=`cb9f52e3`; inspirations=`7db9a610`, `8246fa4c`

## Why this mutation
This evolution combines the robust microstructure-aware mechanisms of the high-fitness lineage with targeted improvements in signal responsiveness and regime filtering. By reducing smoothing windows and integrating macro-conditioned tilts, we address the turnover penalties and performance inconsistency identified in the lineage while maintaining the proven Parkinson-volatility scaling.

## Insights used
- High signal turnover (277.6) significantly penalizes fitness (turnover_reg=0.694). The factor is too sensitive to daily noise; increase DECAYLINEAR windows for momentum (40) and volatility proxy (20) to smooth rankings.
- The Martin ratio is poor (-4.674), indicating inconsistent performance across sub-periods. Incorporate a regime-switching mechanism using USDRUB or RUONIA volatility to filter signals when market stability is low.
- To improve information horizon (4.4 bars), introduce a lagged cross-sectional interaction. Correlate current residual returns with lagged MKT_RET to exploit lead-lag beta effects.

## Concrete changes from the parent
1. **Implemented a regime-sensitive signal filter based on USDRUB volatility; specifically, scaling the factor by the inverse of rolling USDRUB volatility.** — This change dampens signal aggression during periods of high currency volatility, where market-wide shocks dominate, thus improving consistency across different macro regimes and addressing the poor Martin ratio.
2. **Optimized smoothing parameters by replacing fixed EMA with aggressive decay-weighted momentum; specifically, lengthening the base window to 50 days.** — Extending the decay horizon helps reduce high-frequency noise that was driving excessive turnover, while maintaining responsiveness to persistent trends compared to standard moving averages.
3. **Integrated an idiosyncratic lead-lag component using lagged market return residuals; specifically, adding a cross-sectional interaction term: resid_ret * mkt.shift(1).** — Exploiting the lead-lag relationship between market returns and security performance helps capture systematic underreaction, which directly improves the information horizon and addresses low RankICIR recency.

