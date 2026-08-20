# Factor `965869f9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`da23dc52`; explore=`014342e3`; inspirations=`41b2adb7`, `a6e03cea`

## Why this mutation
The program currently suffers from high turnover and noise due to insufficient signal smoothing and over-sensitive microstructure proxies. By introducing a longer-horizon trend component (TS_MEAN) to the gap signal and increasing the smoothing window (EMA), we stabilize the rank autocorrelation and reduce turnover regularizer impact, while maintaining the non-canonical style profile.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (98.3) heavily penalizes fitness. The 10-day EMA smoothing is too reactive. Increase smoothing window or use DECAYLINEAR to improve autocorrelation and reduce turnover costs.
- [strategy_mutation][fragile][medium]: The current IC decay horizon is 3 bars. The model is too short-term for MOEX liquidity; extending the signal horizon via longer-window TS_MEAN of the gap helps.
- [strategy_mutation][beneficial][low]: The alpha is currently style-neutral (style_max_corr 0.08). Avoid adding pure momentum components to keep the niche status while refining existing spread/liquidity logic.

## Concrete changes from the parent
1. **Increased signal smoothing by extending the EMA window from 10 to 45 bars.** — The 10-day window was too reactive to microstructure noise, causing the signal to churn excessively. Extending this to 45 days stabilizes the rank ordering, directly addressing the high signal_turnover_ann penalty.
2. **Extended the information horizon of the overnight gap signal using a 20-day trailing mean (TS_MEAN).** — Short-term gap signals are prone to noise in the MOEX environment. By buffering the gap signal with a 20-day mean, we capture more persistent sentiment trends and improve signal decay, directly correcting the short 3-bar decay horizon.

