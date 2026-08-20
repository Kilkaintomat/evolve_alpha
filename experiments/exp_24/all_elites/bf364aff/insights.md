# Factor `bf364aff` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`98a6f4be`; explore=`a53b1fe3`; inspirations=`aea206d9`, `c8542660`

## Why this mutation
The current mechanism suffers from excessive churn (signal_turnover_ann=74.6) and high style correlation. By replacing the brittle 20-bar DECAYLINEAR with a 90-bar EMA and damping the volatility-of-volatility (Parkinson) component with a more robust percentile-based approach, we stabilize the signal and improve the recency-weighted fitness.

## Insights used
- High turnover (74.6) is severely penalizing the fitness (turnover_reg: 0.186). The 20-bar DECAYLINEAR smoothing is insufficient. Extend the smoothing horizon to 60-120 bars to improve rank autocorrelation.
- Style correlation (0.771) is high, indicating proximity to momentum. Introduce a 'gap risk' filter (open/close ratio) to capture overnight/intraday signal divergence, distancing from pure price-momentum.

## Concrete changes from the parent
1. **Increased smoothing horizon from 20-bar DECAYLINEAR to 90-bar EMA.** — Extending the smoothing window forces the signal to prioritize persistent trends over transient microstructure noise, which directly reduces signal churn and the associated penalty.
2. **Added an overnight gap risk filter (open/close ratio) to the signal synthesis.** — Integrating the gap-risk component helps distinguish between overnight drift and intraday momentum, effectively reducing crowding in the pure momentum style niche.
3. **Replaced ZSCORE on Parkinson volatility with a rank-based normalization.** — ZSCORE is sensitive to outliers in volatility regimes; using rank-based normalization ensures the dampening factor remains within a stable, predictable distribution.

