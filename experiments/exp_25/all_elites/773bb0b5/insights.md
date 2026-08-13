# Factor `773bb0b5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3c29ab79`; explore=`9024d363`; inspirations=`1e725c2a`, `e0af473d`

## Why this mutation
The existing strategy relies on a flawed Parkinson volatility calculation and simplistic VWAP pressure. By correcting the volatility logic and introducing an overnight gap signal combined with an abnormal volume filter, we diversify the information source and reduce reliance on single-anomaly microstructure, targeting both improved signal quality and reduced turnover.

## Insights used
- High signal turnover (35.1) significantly penalizes fitness. Currently using 60-day DECAYLINEAR; consider increasing smoothing window or adding a more aggressive sign-consistency filter to reduce portfolio churn.
- The variable 'l' is incorrectly defined as 'panel['high'].unstack('secid')'. This mistake in the Parkinson range calculation introduces biased volatility estimates and harms signal precision.
- Implement an overnight gap signal (Open/Close ratio) to complement existing intraday VWAP pressure; diversifying the information source will reduce reliance on a single microstructure anomaly.

## Concrete changes from the parent
1. **Corrected the Parkinson range volatility calculation and implemented a cross-sectional abnormal volume filter.** — The previous code contained a critical bug in the 'l' (low) variable definition. Fixing this ensures the Parkinson range volatility reflects true intraday price movement, which stabilizes the signal denominator and improves factor precision.
2. **Integrated an overnight gap signal ((Open/PreviousClose) - 1) into the core alpha mechanism.** — Diversifying from pure intraday VWAP pressure by adding overnight information helps capture different microstructure dynamics. This reduces reliance on a single anomaly and provides a more robust signal source that complements the volume-based liquidity filter.
3. **Increased the DECAYLINEAR smoothing window to 90 days with a stricter volume threshold.** — To reduce turnover costs and signal churn (a major fitness drag), we extended the temporal smoothing window and added a volume-based gate. This ensures the factor captures persistent trends rather than transient daily noise, better aligning with the 126-bar fitness evaluation.

