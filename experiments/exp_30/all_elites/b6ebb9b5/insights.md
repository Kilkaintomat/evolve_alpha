# Factor `b6ebb9b5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`88a25a35`; explore=`b3a86318`; inspirations=`3d70a220`, `ae5329f3`

## Why this mutation
The current signal suffers from excessive smoothing (60-bar decay) which kills the information horizon and leads to poor RankIC. I am reinventing the mechanism by replacing the static decay with an Amihud-style liquidity-adjusted reversal, combined with a dynamic volatility-scaled intraday pressure metric to improve information capture while keeping turnover manageable.

## Insights used
- Factor signal is too smooth (autocorr 0.999). High smoothing with DECAYLINEAR(60) leads to massive information decay and poor RankIC. Reduce window to 5-10 bars to capture faster microstructure.
- Current signal (TS_MIN/close) is a basic reversal proxy. Introduce price-volume interaction (e.g., turnover-weighted reversal) to improve rank correlation, as the current RankIC is near zero (0.0011).
- Style_max_corr of 0.726 indicates a momentum-reversal hybrid clone. Shift to a liquidity-based mechanism (e.g., Amihud illiquidity) to lower style correlation and increase library diversity.

## Concrete changes from the parent
1. **Replaced static 60-bar decay with a liquidity-conditioned reversal mechanism.** — By scaling the reversal signal by the Amihud ratio (abs(ret)/value), we prioritize reversals in names where price moves are not supported by volume, reducing noise and aligning with liquidity-based anomaly targets.
2. **Implemented intraday pressure normalization using VWAP deviation.** — Integrating the deviation of close from VWAP captures microstructure-driven inefficiencies that are not reflected in simple daily returns, providing a more robust signal for reversals.

