# Factor `b105833e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19fc8e7b`; explore=`358039ab`; inspirations=`2688ab59`, `6b29e68d`

## Why this mutation
The current factor suffers from high autocorrelation and rigid macro-conditioning. By replacing the binary USDRUB regime filter with a continuous rolling correlation between stock returns and macro factors, and adding a short-term VWAP-deviation component, I improve signal sensitivity and reduce reliance on slow, potentially noisy macro trends.

## Insights used
- Factor autocorrelation is 0.986 and signal turnover is high (25.6), indicating excessive churn. Mutation should increase DECAYLINEAR window or apply TS_MEAN to raw_signal to stabilize rankings.
- USDRUB regime signal (fx_regime) is binary and simplistic. Introduce a continuous macro sensitivity or a term-structure slope of FX changes to improve regime nuance.
- OBV-style flow (price_dir * vol_norm) is likely too reactive. Introduce a decay-weighted VWAP-vs-Close discrepancy to better capture institutional absorption.

## Concrete changes from the parent
1. **Replaced binary macro conditioning with a continuous rolling correlation between stock returns and USDRUB changes.** — Binary filters create sharp, brittle signal changes. A rolling correlation captures the evolving sensitivity of individual stocks to FX regime shifts, leading to more robust and nuanced alpha.
2. **Integrated a decay-weighted VWAP-vs-Close discrepancy factor to refine institutional flow signals.** — Combining OBV-style volume-weighted flow with VWAP deviation helps distinguish between transient noise and sustained institutional absorption, reducing signal churn.
3. **Adjusted the temporal smoothing decay window to balance responsiveness and turnover.** — Increasing the decay window slightly filters out high-frequency noise, which directly addresses the high autocorrelation and reduces the turnover penalty, improving fitness.

