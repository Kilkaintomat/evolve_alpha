# Factor `7456990f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3922b5de`; explore=`8a2b5977`; inspirations=`adc74e75`, `1da7a260`

## Why this mutation
I replaced the high-autocorrelation liquidity signal with a multi-horizon Parkinson range volatility and volume-interaction signal. This preserves the volume-to-volatility regime logic while introducing microstructure-sensitive components to improve RankIC and lower style correlation.

## Insights used
- Factor uses volume-to-volatility ratio, but it is currently highly correlated with style anchors (style_max_corr=0.814). Shift mechanism to non-linear volume-price interaction like price range (High-Low) scaled by volume.
- factor_autocorr_raw is 0.994, indicating excessive smoothness. Reducing the DECAYLINEAR window from 60 to 20-30 days will increase responsiveness and likely improve the RankIC without excessive penalty.
- Incorporate Parkinson range vol (High/Low) or intraday gap data (Open vs Close) to capture microstructure inefficiencies instead of raw return variance.

## Concrete changes from the parent
1. **Implemented Parkinson range-based volatility as a microstructure proxy; replaced TS_STD(return) with (log(high/low))^2.** — Parkinson range volatility is more efficient than return-based volatility for capturing intraday price range information, reducing noise from sampling frequency and improving RankIC.
2. **Reduced DECAYLINEAR smoothing window from 60 to 25 days.** — Lowering the decay window makes the factor more responsive to recent market regimes, addressing the issue of excessive autocorrelation (0.994) while maintaining enough persistence to keep turnover under control.
3. **Integrated an overnight gap (open/close.shift(1)) component into the signal.** — Overnight drift is a distinct source of alpha compared to pure intraday momentum, helping to diversify the mechanism and reduce style correlation with standard persistence factors.

