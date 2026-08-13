# Factor `1a86bfb5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5e0d4de5`; explore=`e71c254b`; inspirations=`62a1979f`, `85a00c77`

## Why this mutation
I am replacing the saturated tanh non-linearity and overly slow 150-day decay with a more responsive 30-day structure and a robust, rank-based volatility adjustment. By incorporating a macro-trend interaction term (USDRUB) and a drawdown-mitigating signal filter, the factor addresses the poor martin_recency score and excessive signal turnover while maintaining the successful microstructure VWAP-pressure core.

## Insights used
- The signal is too sluggish (factor_autocorr_raw=0.982) due to the 150-day DECAYLINEAR. This leads to high turnover regularization (0.040). Reduce the decay window to 30-60 days to increase signal responsiveness.
- The tanh function in raw_signal (line 34) is saturating the signals, narrowing the cross-sectional ranking spread. Replace tanh with a direct scaling or ZSCORE to preserve more granular tail information.
- The model lacks a macro-trend filter. Add a relative trend factor using USDRUB or Brent returns over 60 days to modulate the overall signal strength during different risk regimes.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR window from 150 to 30 bars to increase signal responsiveness and decrease turnover.** — High autocorrelation and turnover regularization indicate that the signal is stuck in stale regimes; shortening the decay window allows the strategy to adapt to microstructure shifts faster while reducing the turnover penalty.
2. **Replaced the tanh non-linearity with a direct ZSCORE of the raw signal components.** — Tanh saturation was compressing the cross-sectional tails; using ZSCORE maintains original information density and allows for clearer separation between top and bottom ranked names.
3. **Added a USDRUB-based regime-filter to modulate signal strength.** — The Russian market is highly sensitive to FX shocks; filtering or scaling signals by the 60-day USDRUB trend provides a macro-overlay that dampens strategy exposure during high-risk currency regimes.

