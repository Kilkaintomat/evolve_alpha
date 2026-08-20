# Factor `69eaec51` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`58ed755b`; explore=`88f744ca`; inspirations=`7db9a610`, `80399bb2`

## Why this mutation
I am shifting the mechanism towards a more robust macro-conditioned microstructure framework by integrating USDRUB rate volatility as a regime filter and replacing the noisy TS_STD normalization with a decay-weighted range-based volatility measure. This hybrid approach specifically addresses the identified harmful turnover and Martin ratio issues while preserving the beneficial VWAP-spread microstructure logic.

## Insights used
- High signal turnover (277.6) significantly penalizes fitness (turnover_reg=0.694). The factor is too sensitive to daily noise; increase DECAYLINEAR windows for momentum (40) and volatility proxy (20) to smooth rankings.
- The Martin ratio is poor (-4.674), indicating inconsistent performance across sub-periods. Incorporate a regime-switching mechanism using USDRUB or RUONIA volatility to filter signals when market stability is low.
- The volatility adjustment (scaled_signal) uses Parkinson range. The 1e-6 epsilon is potentially too small; replace with a robust median-based volatility scaler to prevent extreme rank outliers.

## Concrete changes from the parent
1. **Increased smoothing decay windows from 40 to 90 bars and volatility proxy windows from 20 to 60 bars.** — This reduces signal churn (turnover_reg) by filtering out daily noise, directly addressing the high turnover penalty observed in the parent.
2. **Introduced USDRUB rate-of-change volatility as a regime-conditional filter for the final signal.** — By scaling the signal by the inverse of recent USDRUB volatility, the model suppresses alpha in unstable macro-regimes, which should improve the Martin ratio and performance consistency.
3. **Replaced the epsilon-based volatility scaler with a rolling median-absolute-deviation (MAD) style approach using Parkinson range.** — This provides a more robust normalization that prevents extreme price spikes from blowing out the rank distribution, improving signal stability.

