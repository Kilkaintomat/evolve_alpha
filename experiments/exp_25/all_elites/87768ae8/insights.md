# Factor `87768ae8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96cf0863`; explore=`ff08e68d`; inspirations=`573354cd`, `e41d4f62`

## Why this mutation
The signal turnover was too high (81.2) due to a short 12-bar decay, incurring a severe turnover penalty. I have lengthened the decay window to 60 bars to stabilize the signal and replaced the brittle (h-l) normalization with a 20-day standard deviation of log returns to reduce noise, as highlighted by the high MDD.

## Insights used
- [strategy_mutation][beneficial][high]: The current turnover is too high (81.2), causing a large regularizer penalty (0.203). Increase the DECAYLINEAR window from 12 to 60+ to stabilize the signal and reduce turnover.
- [threshold_tuning][fragile][medium]: Pressure is currently normalized by (h-l). Given the high MDD (0.504), replace (h-l) with a smoother volatility measure like 20-day Parkinson range or TS_STD of log returns to reduce signal noise.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 12 to 60 bars.** — Extending the window reduces signal churn and turnover penalty while aligning the information decay with the 3-point execution fee structure, improving net fitness.
2. **Replaced the daily high-low range with a 20-day rolling standard deviation of log returns for normalization.** — Using a smoother volatility measure reduces signal noise, directly addressing the high MDD observed in the parent strategy.

