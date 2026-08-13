# Factor `923426aa` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`86ac325a`; explore=`536697fa`; inspirations=`91914eac`, `a4206fc8`

## Why this mutation
We address the sluggishness and poor beta-neutrality by integrating a faster overnight gap mechanism and re-centering the signal through beta-residualization. By moving from a static EMA(60) to a more reactive approach, we aim to improve RankIC decay while maintaining turnover discipline.

## Insights used
- Factor turnover is excessive (signal_turnover_ann=168.1) relative to current fitness, leading to a high turnover regularizer (0.420). Use EMA or DECAYLINEAR to smooth raw_signal and improve rank autocorrelation.
- The b2_net_pnl is negative (-0.305), suggesting the current microstructure signal is poorly aligned with beta-residual returns. Incorporate mkt_ret with REGBETA to neutralise market exposure before ranking.
- Introduce a target specifically for overnight returns (gap behavior) or cross-sectional lead-lag effects, which are not currently addressed in the signal synthesis logic.

## Concrete changes from the parent
1. **Implemented beta-neutralization by subtracting the trailing 20-day beta-adjusted market return from the daily total return.** — This directly addresses the negative b2_net_pnl insight, ensuring the factor captures idiosyncratic stock-specific skill rather than broad market drift.
2. **Added an overnight gap signal (log(open/prev_close)) and integrated it into the signal synthesis as a normalized Z-score component.** — Capturing overnight information leakage diversifies the microstructure signal, providing a faster response to information than purely intraday price pressure.
3. **Reduced signal smoothing window from EMA(60) to EMA(10) and applied Z-score normalization across all components before summation.** — Shortening the window mitigates the signal stagnation (high rank autocorrelation) observed in previous iterations while normalization prevents any single feature from dominating the cross-section.

