# Factor `ed435038` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01ae5e4a`; explore=`188b8969`; inspirations=`64e2198e`, `16849486`

## Why this mutation
The signal turnover and autocorrelation are high, suggesting the previous heavy reliance on DECAYLINEAR(60) is causing lag and turnover penalties. By introducing a non-linear SIGNEDPOWER activation to amplify conviction and replacing the simple liquidity filter with a more granular volatility-adjusted turnover metric, we create a more responsive signal mechanism that better isolates idiosyncratic performance.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [policy_bias]

## Concrete changes from the parent
1. **Reduced smoothing window from 60 to 30 days and added SIGNEDPOWER activation to the conviction term.** — Shortening the decay window increases signal responsiveness to market micro-regimes, while SIGNEDPOWER(..., 2) amplifies high-conviction signals, focusing the ranking on the most statistically significant opportunities.
2. **Replaced the simple turnover ranking with an Amihud-style impact measure (abs(ret)/value).** — This provides a direct measure of intraday liquidity friction, allowing the model to distinguish between genuine institutional flow and noise, which stabilizes the beta-neutral book performance.

