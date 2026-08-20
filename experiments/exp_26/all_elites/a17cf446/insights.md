# Factor `a17cf446` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`eb40344a`; explore=`a202babd`; inspirations=`b64be66d`, `44c94f0c`

## Why this mutation
I am introducing a combination of intraday gap analysis and microstructure-based liquidity modeling to replace the ineffective, sluggish Corwin-Schultz estimate. By integrating a 5-day median-filtered spread and scaling by volatility, the signal should maintain responsiveness while tempering the noise that dominated the parent logic.

## Insights used
- [strategy_mutation][harmful][high]
- [feature_engineering][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated overnight returns (open/prev_close) to capture gap-fill dynamics, augmenting local microstructure signals.** — Overnight gaps often harbor distinct informational content from intraday price-to-VWAP deviations; adding them provides a more balanced alpha source that is not purely dependent on high-frequency microstructure.
2. **Replaced the raw Corwin-Schultz spread with a 5-day median-filtered estimator and applied rank-based normalization.** — Median filtering effectively suppresses the outliers and noise in the Corwin-Schultz calculation, while rank-based normalization prevents extreme volatility spikes from dominating the final factor ranking.
3. **Reduced EMA smoothing span from 60 to 10 days.** — The 60-day window was excessively slow (autocorr 0.991), causing high IC decay and poor reactivity. A 10-day window improves signal relevance and aligns better with the required turnover/penalty profile.

