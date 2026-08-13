# Factor `003bceab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e71c254b`; explore=`5e0d4de5`; inspirations=`62a1979f`, `e7b15cad`

## Why this mutation
The signal was sluggish and over-dampened by a long 150-day decay. I introduced a more responsive 60-day turnover calibration, replaced the saturating tanh with a robust ZSCORE, and added a volatility-adjusted macro-trend filter to improve regime adaptability.

## Insights used
- [strategy_mutation][beneficial][high]: The signal is too sluggish (factor_autocorr_raw=0.982) due to the 150-day DECAYLINEAR. This leads to high turnover regularization (0.040). Reduce the decay window to 30-60 days to increase signal responsiveness.
- [threshold_tuning][rigid][medium]: The tanh function in raw_signal (line 34) is saturating the signals, narrowing the cross-sectional ranking spread. Replace tanh with a direct scaling or ZSCORE to preserve more granular tail information.
- [strategy_mutation][beneficial][high]: The model lacks a macro-trend filter. Add a relative trend factor using USDRUB or Brent returns over 60 days to modulate the overall signal strength during different risk regimes.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR window from 150 to 60 days to improve responsiveness and reduce signal lag.** — High lag in signal generation causes the factor to miss fast-moving microstructure opportunities; a 60-day window provides a better balance between persistence and responsiveness.
2. **Replaced the saturating tanh function with a cross-sectional ZSCORE to maintain granular signal dispersion.** — Tanh limits the impact of extreme values, but also compresses the information in the tails; ZSCORE preserves the rank-relative strength of every security.
3. **Added a macro-trend volatility filter using 60-day USDRUB returns to modulate signal exposure during high-stress currency regimes.** — Conditioning micro-signals on macro-regime indicators helps avoid trading in environments where the alpha mechanism is likely to break down due to external shocks.

