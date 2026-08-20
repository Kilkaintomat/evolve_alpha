# Factor `c1c8c8f6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77157663`; explore=`2a91a6ad`; inspirations=`55bc28fd`, `64169dbc`

## Why this mutation
The existing strategy exhibits high turnover and low autocorrelation, indicating fragmented trend signals and noisy microstructure reversion. I will stabilize the signal by lengthening the trend window, replacing the linear risk-gate with a non-linear responsive threshold, and normalizing components using cross-sectional ZSCORE to improve blend stability.

## Insights used
- Factor exhibits high turnover (182.9) and low autocorrelation (0.55), hurting net PnL. Increase decay periods in DECAYLINEAR and use longer-term SMA for vol_gate to stabilize the signal and reduce turnover regularizer penalty.
- The Parkinson volatility gate currently scales the signal linearly. Given the negative martin_recency (-2.691), consider a non-linear or threshold-based gate to penalize extreme high-volatility regimes more aggressively.
- The signal combination weights (0.7, 0.3) are arbitrary. Use a cross-sectional ZSCORE to dynamically normalize before blending, or explore an optimization to identify weights that maximize the RankICIR instead of hardcoding.

## Concrete changes from the parent
1. **Extended decay window and smoothed volatility baseline; specifically, increased DECAYLINEAR from 60 to 120 bars and changed the Parkinson range volatility gate from a simple RANK-based linear scale to an inverse exponential dampener (1 / (1 + 10 * vol_rank)).** — This stabilizes the signal against high-frequency noise and reduces turnover. The non-linear volatility dampener more aggressively penalizes high-volatility regimes, which helps improve the Martin ratio by avoiding volatile, low-quality trend periods.
2. **Dynamic component normalization; replaced static weightings with ZSCORE normalization of trend and microstructure reversion before combining.** — Normalizing components to a common cross-sectional unit (ZSCORE) ensures their relative contributions to the final signal remain consistent across different market regimes, preventing one component from dominating due to scale differences.

