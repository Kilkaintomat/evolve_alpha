# Factor `cdfeadf9` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`197ef987`; explore=`ea667da2`; inspirations=`e46f4fbc`, `9333400d`

## Why this mutation
The signal integrates momentum and microstructure, but currently suffers from excessive turnover (77.1) relative to its persistence, which erodes fitness. By lengthening the final decay smoothing window to 21 bars and moving to a 60-day window for the volatility gate, we improve signal stability and reduce the turnover regularizer penalty.

## Insights used
- The signal integrates momentum and microstructure, but signal_turnover_ann (48.2) is high relative to the slow factor_autocorr_raw (0.952). Reduce blending of fast components to lower turnover costs.
- The Parkinson regime gate (regime_gate) uses a 20-day EMA. Volatility-based gating often works better with longer windows to capture regime shifts rather than daily noise. Increase EMA to 60 days.
- The 8-bar DECAYLINEAR in the final step is too aggressive, contributing to high signal turnover. Lengthening this window to 21 bars will stabilize the ranking and reduce the 0.193 turnover penalty.

## Concrete changes from the parent
1. **Increase final DECAYLINEAR smoothing window to 21 bars.** — Lengthening the smoothing window reduces high-frequency noise and stabilizes the ranking, which directly decreases signal turnover and the associated penalty.
2. **Extend Parkinson volatility EMA window to 60 days.** — Increasing the volatility gate window helps capture structural regime shifts instead of transient daily volatility spikes, leading to more robust risk gating.
3. **Introduce a Rank-based weighting for spread_proxy.** — Replacing arbitrary weights with relative cross-sectional ranks ensures that microstructure signals contribute proportionally to their cross-sectional significance.

