# Factor `b6f24fdf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`67b81d7c`; inspirations=`ee1e5806`, `df91eaf6`

## Why this mutation
I am modifying the signal construction to incorporate structural flow anomalies while addressing the high turnover caused by excessive smoothing windows in the parent. By switching to a volatility-ranked decay approach and centering the liquidity filter, I expect to improve both the information horizon and the turnover penalty profile.

## Insights used
- strategy_mutation
- liquidity_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced monolithic 252/504-day decay windows with a 60/120-day decay blend.** — The original extremely long windows induced excessive lag and signal persistence that did not translate into better performance; shorter windows improve responsiveness to recent market regimes while still mitigating high-frequency noise.
2. **Integrated VWAP-to-close deviation as a microstructure anomaly.** — Adding a relative pricing efficiency metric captures short-term microstructure drift that standard momentum or fundamental factors miss, helping to diversify the alpha source.
3. **Increased relative weight of the Amihud liquidity filter.** — Prioritizing more liquid, lower-cost names in the signal weighting helps reduce the effective execution drag, which is a major contributor to the current high turnover regularizer.

