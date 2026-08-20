# Factor `bac7641a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b56eb511`; explore=`31a21ff8`; inspirations=`acd4a731`, `358039ab`

## Why this mutation
The current signal suffers from excessive turnover and rigid persistence that misses regime shifts. I am introducing a volatility-scaled gap component to capture overnight information while using a shorter, adaptive liquidity-weighted drift to increase responsiveness to market microstructure changes.

## Insights used
- The signal uses a liquidity-weighted drift (rank_ic=0.01) but the extremely high factor_autocorr_raw (0.998) indicates excessive persistence, causing the model to miss regime shifts. Introduce time-varying volatility scaling to improve responsiveness.
- Current signal relies on volume-weighted drift. Incorporate a 'gap' component (open/close ratio) to capture overnight information, which is currently ignored, potentially increasing signal independence from standard momentum clones (style_max_corr=0.678).
- Replace the raw Amihud divisor with a rank-based transform or log-transform to stabilize the cross-sectional distribution.

## Concrete changes from the parent
1. **Introduced an overnight gap component scaled by inverse realized volatility.** — Overnight information is a distinct source of alpha. Scaling by inverse volatility ensures that the signal does not become dominated by high-volatility, low-information gaps, improving beta-neutral book stability.
2. **Replaced raw Amihud divisor with a log-ranked transform.** — Raw Amihud values are highly skewed and volatile; using a log-ranked transform stabilizes the denominator in the signal composite, preventing extreme outliers from skewing the cross-sectional ranking.
3. **Shortened the primary DECAYLINEAR window and made drift weights adaptive.** — Extensive persistence (autocorr ~0.99) is currently hindering adaptation. Shortening the window and balancing the drift components allows the model to react faster to regime shifts.

