# Factor `6605082b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7439d5d`; explore=`b9d5d384`; inspirations=`44bc2643`, `6ce48835`

## Why this mutation
The current factor suffers from high turnover (187.1) and low rank stability. By replacing short-term volatile proxies with longer-horizon decay-weighted momentum and smoothing the macro regime adjustments, we expect to stabilize rank autocorrelation and significantly reduce the turnover-related fitness penalty.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Replaced short-term EMA and 20-day Parkinson volatility with long-horizon DECAYLINEAR smoothing (60-120 days).** — Increasing the lookback window stabilizes the momentum signal and reduces noise-driven trading, which is essential to lower the signal turnover and improve the RankICIR.
2. **Stabilized FX regime scaling by using a 60-day instead of 20-day rolling standard deviation.** — Short-window macro adjustments are prone to high-frequency noise. A longer window captures regime shifts more reliably without overreacting to idiosyncratic daily FX fluctuations.

