# Factor `db5e4b9e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3b9dce41`; explore=`77c3943f`; inspirations=`98d0ab08`, `db9e0467`

## Why this mutation
I am refining the intraday reversal mechanism while simultaneously reducing the signal decay window to 10 days to increase responsiveness, addressing the high factor autocorrelation and slow decay captured in the lineage. I also replaced the static Parkinson volatility scaling with a ZSCORE-based dampener to stabilize the cross-sectional distribution, effectively guarding against outlier scaling.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 20 to 10 days.** — This increases signal responsiveness and captures faster alpha decay, directly addressing the excessive smoothing (high factor_autocorr_raw) observed in the lineage.
2. **Replaced Parkinson volatility divisor with a ZSCORE-based dampener.** — Using ZSCORE on volatility metrics prevents extreme outlier scaling in the cross-section, ensuring more stable signal dispersion and protecting the ranking from sensitivity to volatility spikes.
3. **Increased the weight of the intraday reversal component and added an overnight gap component.** — The lineage indicates intraday reversal is the strongest performance driver; augmenting this with an overnight gap factor captures distinct microstructure frictions, broadening the anomaly base.

