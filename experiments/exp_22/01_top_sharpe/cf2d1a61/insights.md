# Factor `cf2d1a61` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09de4a53`; explore=`d0c8082d`; inspirations=`62f79f00`, `57e0a781`

## Why this mutation
The current signal has excessive turnover and high volatility sensitivity. I am introducing a multi-day EMA for the gap signal to improve signal persistence, adding a skewness filter to distinguish trend quality, and adjusting volatility-scaling to penalize high-volatility regimes rather than amplifying them.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (131.5) and factor_autocorr_raw (0.770) drag fitness via turnover_reg. Current signal is too noisy; implement adaptive smoothing or longer-term decay for constituent components.
- [strategy_mutation][beneficial][medium]: The overnight gap_signal (RANK(gap) * RANK(rel_vol)) uses 1-day momentum. Replace with a multi-day EMA of gaps to improve information horizon and reduce excess churn.
- [strategy_mutation][beneficial][low]: The trend_signal (EMA(res_ret, 40) / TS_STD) is the strongest component. Optimize this by adding a skewness filter to distinguish between trend persistence and volatile exhaustion.
- [threshold_tuning][fragile][medium]: The vol_term_struct divisor (1.0/(vol_term_struct.pow(0.5) + 1e-9)) is currently amplifying volatility-prone names. Re-evaluate this scaling to penalize, not boost, high-volatility regimes.

## Concrete changes from the parent
1. **Replaced 1-day momentum gap signals with a multi-day EMA (window 20) to smooth information absorption.** — High turnover is a primary fitness drag. Using a multi-day EMA for gap signals reduces sensitivity to daily micro-noise, increasing signal autocorrelation and reducing churn.
2. **Integrated a trend-skewness filter (TS_SKEW(res_ret, 60)) to modulate the primary trend signal.** — Trend persistence is often invalidated by extreme volatility. Scaling the trend signal by recent return skewness helps filter out momentum driven by transient exhaustion.
3. **Inverted the volatility term structure scaling factor from 1/vol_term_struct to a direct penalty scaling factor.** — Amplify-volatility logic was identified as fragile; re-orienting the scaling ensures that high-volatility regimes are actively penalized in the ranking.

