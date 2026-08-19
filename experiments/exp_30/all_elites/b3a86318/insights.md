# Factor `b3a86318` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`46a6932f`; explore=`a372184d`; inspirations=`51d9f814`, `24897946`

## Why this mutation
I am combining the volume-conditioned reversal mechanism with a longer-term memory (60-bar DECAYLINEAR) to resolve the high-turnover failure identified in recent lineage. By replacing the 5-bar window with a 60-bar decay and incorporating Parkinson volatility to normalize the signal, I expect to improve robustness and reduce turnover costs.

## Insights used
- The current signal has excessive turnover (1726.0) causing a high turnover penalty (4.315).
- Replace the short-term 5-bar TS_MIN with a longer window or decay function to reduce churn and improve net PnL.
- The factor relies on raw low-to-close proximity, which is noisy at hourly intervals. Incorporate volume-based normalization or VWAP-to-close spreads to improve signal robustness.

## Concrete changes from the parent
1. **Replaced short-term lookback (5-bar) with an extended 60-bar DECAYLINEAR filter and incorporated Parkinson volatility normalization.** — High turnover was the primary fitness killer in the previous generation; extending the memory to 60 bars significantly reduces signal churn. Adding Parkinson vol normalization filters out noisy, high-volatility regimes that previously resulted in poor RankIC.

