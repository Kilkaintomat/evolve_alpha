# Factor `93f6d034` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`233d70e0`; explore=`f4b2baf3`; inspirations=`3adc06e7`, `ac5efc83`

## Why this mutation
I am addressing the signal-turnover and IC-decay mismatches by replacing the aggressive 60-day decay with a more responsive 20-day EMA and introducing an intraday-overnight gap component to capture orthogonal microstructure signals. By combining this with cross-sectional Z-score normalization, I stabilize the ranking and reduce the outlier-driven sensitivity that caused high turnover in previous iterations.

## Insights used
- The signal decay (60-bar DECAYLINEAR) is too aggressive given the very low IC decay horizon (2.7 bars), creating a mismatch between signal noise and smoothing.
- Explore 'overnight vs intraday' decomposition. The current VWAP pressure captures intraday, but the price gap (open - prev_close) might provide a orthogonal signal to the microstructure pressure.
- The factor lacks a cross-sectional mean-reverting term. Introduce a cross-sectional ZSCORE to normalize the distribution before ranking to reduce the impact of magnitude-based outliers.

## Concrete changes from the parent
1. **Replaced 60-day DECAYLINEAR with a shorter 20-day exponential moving average (EMA) to better align signal persistence with the observed short IC decay horizon of 2.7 bars.** — The previous smoothing was too long for the signal's information horizon, causing excessive lag and turnover. A 20-day EMA provides a better trade-off between noise reduction and regime responsiveness.
2. **Incorporated an overnight gap component (open - shift(close, 1)) as an orthogonal micro-structure indicator alongside intraday VWAP pressure.** — Decomposing price action into overnight and intraday components captures different liquidity and sentiment drivers, which helps diversify the signal and improves mean-reversion performance.
3. **Introduced a cross-sectional ZSCORE normalization step before final ranking to dampen outlier effects.** — Raw signals often possess fat tails that distort rank-based metrics. Normalizing the cross-section ensures that extreme outliers don't disproportionately drive the factor, leading to more stable long-only book weights.

