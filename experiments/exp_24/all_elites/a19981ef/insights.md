# Factor `a19981ef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a038b5ed`; explore=`eaecdc1c`; inspirations=`7cf4b230`, `0599a098`

## Why this mutation
I am addressing the high turnover problem (200.1) by increasing DECAYLINEAR smoothing from 30 to 90 days and replacing the redundant 250-day beta-neutralization with a more responsive 60-day window and an overnight gap term to capture institution-diffusion anomalies. These changes aim to lower the turnover penalty while increasing idiosyncratic signal quality.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [robustness_tuning][fragile][medium]

## Concrete changes from the parent
1. **Increased DECAYLINEAR smoothing window to 90 days.** — Extending the smoothing window reduces high-frequency noise and churn. This is critical for lowering the annual turnover from 200.1 to a more sustainable level, thereby reducing the large turnover regularizer penalty on fitness.
2. **Integrated an overnight gap return factor (open / shift(close, 1) - 1).** — Adding overnight gap information captures the information diffusion anomaly prevalent in MOEX, which the current intraday-only VWAP signal misses. This complements the microstructure pressure signal.
3. **Reduced REGBETA lookback window from 250 to 60 days.** — A 250-day beta estimate is too lagging for MOEX's regime-sensitive environment. A 60-day window allows beta-neutralization to adapt faster to changing market conditions, improving the idiosyncratic alpha isolation.

