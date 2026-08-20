# Factor `696d48cf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c9da624`; explore=`6c934ec5`; inspirations=`33cd31d5`, `7b871320`

## Why this mutation
Acting on the harmful factor_autocorr_raw (0.941) and fragile martin_recency (-3.221), I removed the redundant smoothing and introduced a volatility-weighted risk measure. By integrating an overnight gap component and shortening the volatility window, I shift the mechanism toward faster regime adaptation while diversifying alpha away from pure momentum clones.

## Insights used
- High factor_autocorr_raw (0.941) indicates a very slow signal. The 10-day DECAYLINEAR smoothing is redundant given the 30-day mean trend. Remove DECAYLINEAR to reduce lag and improve ic_decay_horizon_raw.
- The Parkinson volatility dampener (20d) is too slow for the current market environment. Shorten the window to 10 days to increase rank responsiveness and lower MDD.
- The current mechanism relies heavily on residual momentum. Introduce a 'gap' factor (Open/Close ratio) to capture overnight information, which is currently ignored, to diversify the alpha source away from style clones.

## Concrete changes from the parent
1. **Removed redundant DECAYLINEAR smoothing to reduce signal lag.** — High autocorrelation suggests excessive smoothing; removing the final smoothing pass allows the factor to capture residual return regimes more aggressively.
2. **Shortened the Parkinson volatility dampener window from 20d to 10d.** — Faster responsiveness to volatility regimes helps mitigate MDD during sudden market shocks, critical for stabilizing performance.
3. **Integrated an overnight gap signal (Open/Close ratio) normalized by volume.** — Diversifies the alpha source beyond pure residual momentum by capturing short-term overnight sentiment, reducing reliance on slow-moving price trends.

