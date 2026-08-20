# Factor `ee9c90c0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3c394f58`; explore=`3bf42b02`; inspirations=`94989bd8`, `34b7bb08`

## Why this mutation
I integrated overnight return gaps to diversify the signal mechanism and lowered signal churn by switching from a simple moving average to a decay-linear smoothing function. These changes directly address the high-turnover and style-crowding issues observed in the lineage while introducing a distinct, under-exploited anomaly.

## Insights used
- Introduce a new mechanism: use overnight returns (close-to-open gaps) as a primary factor component.
- High turnover (18.8 vs target <10) erodes fitness. Current DECAYLINEAR(60) is too responsive. Increase DECAYLINEAR to 120 or 150 to reduce churn and stabilize the ranking.
- Introduce a volatility-weighting to the trend component to stabilize the tail signal.

## Concrete changes from the parent
1. **Incorporated overnight price gaps as a novel alpha component; defined as log(open / prev_close).** — Overnight gaps capture distinct risk premiums and information diffusion patterns separate from intraday momentum, effectively lowering style correlation (style_max_corr).
2. **Replaced short-horizon trend consistency with volatility-normalized trend persistence; dividing RSQUARE_T by a 20-day Parkinson range.** — This adjustment stabilizes the signal during high-volatility regimes, preventing the trend-following component from generating excessive noise or unreliable signals.
3. **Extended the signal smoothing window using DECAYLINEAR(120) to replace the 30-day moving average.** — Lengthening the smoothing window significantly reduces signal turnover, which is critical for maximizing fitness given the quadratic turnover penalty.

