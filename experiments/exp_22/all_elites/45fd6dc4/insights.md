# Factor `45fd6dc4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e97b98d6`; explore=`ba949d19`; inspirations=`4d17db06`, `ddd23a8f`

## Why this mutation
The parent factor suffers from high turnover and inconsistent performance across time blocks. I introduce a regime-switching mechanism using USDRUB momentum to adapt to macro conditions, while replacing the 60-day simple trend with a more robust path-quality trend signal to improve consistency.

## Insights used
- turnover_optimization
- signal_stagnation
- parameter_tuning

## Concrete changes from the parent
1. **Replaced the 60-day simple sum trend with a 20-day trend-quality metric involving Parkinson volatility filtering.** — Simple momentum often gets stuck in regimes; incorporating Parkinson volatility as a dampener improves the quality of the trend signal by filtering for idiosyncratic noise.
2. **Introduced USDRUB trend-based regime switching.** — The factor performance was inconsistent across time blocks; scaling the composite signal by USDRUB momentum forces the factor to adapt its stance to macro-driven market regimes.
3. **Increased the DECAYLINEAR smoothing window to 25 bars.** — The parent had high signal turnover (66.0); increasing the smoothing window reduces active trading, lowering transaction costs and improving the turnover-regularized fitness.

