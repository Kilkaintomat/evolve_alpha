# Factor `b97ece66` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9024d363`; explore=`02a34234`; inspirations=`1e725c2a`, `e0af473d`

## Why this mutation
I addressed the high turnover by increasing the smoothing window to 90 bars and introduced a non-linear LOG transformation on the abnormal volume component to dampen its volatility. This maintains the effective microstructure mechanism while making the signal more robust to noise and reducing churn-induced costs.

## Insights used
- [strategy_mutation][beneficial][high]
- [signal_mechanics][fragile][medium]
- [microstructure_analysis][rigid][medium]

## Concrete changes from the parent
1. **Increased signal smoothing from 30 to 90 bars via DECAYLINEAR to reduce rank autocorrelation and turnover.** — High churn directly penalized fitness; a longer decay window aligns the signal persistence with the 126-bar block evaluation, reducing unnecessary rebalancing.
2. **Applied LOG transformation to the abnormal volume ratio to dampen extreme outliers.** — Abnormal volume can be highly volatile; LOG compression prevents explosive volume events from disproportionately driving the cross-sectional ranking.
3. **Integrated Parkinson range volatility as a risk-weighting divisor.** — Mean-reversion signals based on VWAP divergence often fail during high-volatility regimes; weighting by Parkinson range effectively scales down the signal when price exhaustion is likely just market noise.

