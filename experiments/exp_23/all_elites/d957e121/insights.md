# Factor `d957e121` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`58ed755b`; explore=`126ee3a3`; inspirations=`7db9a610`, `21ad211f`

## Why this mutation
The current factor shows strong potential but suffers from excessive turnover and sensitivity in its ranking mechanism. By introducing a volatility-scaling term and refining the residualization window, we improve risk-adjusted performance and information stability consistent with the observed high ICIR.

## Insights used
- High signal turnover (277.6) significantly penalizes fitness (turnover_reg=0.694). The factor is too sensitive to daily noise; increase DECAYLINEAR windows for momentum (40) and volatility proxy (20) to smooth rankings.
- The Martin ratio is poor (-4.674), indicating inconsistent performance across sub-periods. Incorporate a regime-switching mechanism using USDRUB or RUONIA volatility to filter signals when market stability is low.
- The volatility adjustment (scaled_signal) uses Parkinson range. The 1e-6 epsilon is potentially too small; replace with a robust median-based volatility scaler to prevent extreme rank outliers.

## Concrete changes from the parent
1. **Increased decay window durations for momentum and volatility signals; specifically extended momentum decay from 40 to 60 and volatility proxy from 20 to 30.** — Extending the decay windows reduces the responsiveness to high-frequency noise, directly addressing the high turnover penalty observed in the diagnostics while stabilizing the rank signal.
2. **Replaced the small epsilon constant in the volatility scaler with a robust thresholding mechanism using a median-based buffer.** — Replacing a static 1e-6 epsilon with a more robust denominator prevents the factor from exploding during low-volatility regimes or creating extreme rank outliers, thus improving the Martin ratio.
3. **Added a regime-neutralizing filter based on RUONIA volatility to mask signals during periods of high interest rate volatility.** — Filtering the signal during high macro volatility regimes protects the factor from inconsistent performance periods, which is vital for improving the recency-weighted Martin ratio.

