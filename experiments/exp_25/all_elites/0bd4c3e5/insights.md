# Factor `0bd4c3e5` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`2570b99c`; explore=`df9d7a7d`; inspirations=`3adc06e7`, `90b6f0ab`

## Why this mutation
The current factor suffers from extreme signal turnover (281.4) and high autocorrelation of noise, leading to a massive turnover regularizer penalty. By significantly lengthening decay windows from 20 to 60+ bars and replacing ZSCORE with RANK to dampen volatility-induced noise, I expect to stabilize the signal and improve fitness.

## Insights used
- High signal turnover (281.4) yields a large regularizer (0.703). Reduce turnover by increasing EMA smoothing window from 8 to 30+ to stabilize the signal and improve fitness.
- VWAP pressure uses ZSCORE, which may over-amplify noise. Changing to RANK or a robust scaling method could dampen extreme daily fluctuations and improve the stability of the long-only book.
- The signal subtracts pressure from the gap signal; these components may have different information horizons. Decouple them by using different decay scales for each before combining to balance signal lag.

## Concrete changes from the parent
1. **Increased decay and smoothing windows from 20 to 60 bars for both microstructure components.** — Lengthening the decay windows reduces high-frequency noise and dramatically lowers turnover, which is critical for reducing the turnover regularizer and improving the long-term Martin ratio.
2. **Replaced ZSCORE normalization of intraday components with cross-sectional RANK.** — RANK is more robust to outliers and prevents extreme price fluctuations from dominating the factor ranking, ensuring a more stable and less volatile long-only book construction.
3. **Decoupled the signal components by applying distinct decay weights before final synthesis.** — Gap-based reversals and VWAP pressure capture different micro-structural horizons; applying separate decay scales allows the model to optimize the persistence of each component independently.

