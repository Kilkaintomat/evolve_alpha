# Factor `43741620` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5b4a34a7`; explore=`a43503af`; inspirations=`fbfb025b`, `7ce5593b`

## Why this mutation
The current model suffers from extreme signal sluggishness (autocorr 0.998) and low RankICIR due to excessive smoothing. This mutation replaces the brittle double-EMA structure with a more responsive DECAYLINEAR smoothing and introduces an overnight gap component to capture distinct sentiment shifts, aiming to improve both RankIC and recency sensitivity.

## Insights used
- parameter_tuning
- mechanism_expansion
- policy_bias

## Concrete changes from the parent
1. **Replaced double-EMA smoothing with a single DECAYLINEAR filter to improve signal responsiveness while maintaining turnover control.** — Double-smoothing created excessive lag that suppressed alpha; a single decay window aligns better with institutional rebalancing cycles and improves signal decay horizon.
2. **Incorporated an overnight gap component (open/close_prev - 1) into the core signal flow.** — Overnight information is distinct from intraday flow; incorporating it diversifies the signal mechanism and captures alpha missed by pure intraday correlation models.
3. **Applied SIGNEDPOWER to the price-volume correlation component before normalization.** — Non-linear scaling enhances the weight of statistically significant correlations compared to noise, improving the cross-sectional ranking stability.

