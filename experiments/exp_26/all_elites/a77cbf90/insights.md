# Factor `a77cbf90` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e57d9481`; explore=`3a45e369`; inspirations=`543d3c15`, `970285e6`

## Why this mutation
The previous mechanism was a saturated momentum style clone. I replaced it with a multi-factor microstructure approach that combines liquidity-weighted idiosyncratic returns with volume-price correlation and overnight gap anomalies, directly addressing the style_max_corr and Martin ratio weaknesses.

## Insights used
- The signal turnover (29.8) is significantly higher than the 10x target.
- The negative martin_recency (-2.98) indicates inconsistent performance across historical blocks.
- Add a new microstructure mechanism: daily return gap (open/close) vs overnight gap (close_t-1/open_t)

## Concrete changes from the parent
1. **Implemented a multi-factor alpha signal combining idiosyncratic price residuals, volume-driven liquidity pressure, and intraday overnight gaps.** — This replaces a simple TS_RANK momentum signal with a structural microstructure framework, reducing style correlations and capturing non-linear alpha components that persist across market regimes.
2. **Added adaptive volatility normalization using 252-day Parkinson range to scale factor magnitude.** — Normalizing by volatility helps the factor maintain consistent signal strength across varying macro-regimes, addressing the poor Martin ratio and historical performance inconsistency.

