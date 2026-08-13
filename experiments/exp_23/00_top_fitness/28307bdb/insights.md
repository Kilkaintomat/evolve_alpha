# Factor `28307bdb` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f5630865`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `95de52fc`

## Why this mutation
The current factor suffers from high turnover due to overly aggressive EMA smoothing and a rigid vol-gate. By replacing the static vol-gate with a dynamic, regime-aware threshold and reducing the EMA window to capture faster microstructure signals, we expect to lower autocorrelation and improve turnover efficiency.

## Insights used
- turnover_optimization
- risk_management
- threshold_tuning

## Concrete changes from the parent
1. **Implemented non-linear thresholding for the volatility gate using a sigmoidal transformation; specifically, replaced '1.0 / (1.0 + fx_vol*20 + parkinson)' with '1.0 / (1.0 + np.exp(ZSCORE(fx_vol*20 + parkinson)))'.** — This makes the gate less sensitive to extreme outliers while maintaining regime-responsiveness, preventing the factor from shutting down prematurely during periods of high market stress and improving consistency.
2. **Reduced the microstructure spread proxy lookback from 20 bars to 5 bars.** — Microstructure noise is transient; a shorter window captures this information before it is fully incorporated into the price, reducing the signal lag and allowing for a more responsive alpha.
3. **Replaced the 10-bar EMA smoothing with a 5-bar EMA on the final signal.** — Shortening the smoothing window reduces the high signal autocorrelation (currently 0.942), allowing the factor to adapt faster to new information while still penalizing daily noise.

