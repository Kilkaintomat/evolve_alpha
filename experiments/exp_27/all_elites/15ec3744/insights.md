# Factor `15ec3744` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b56eb511`; explore=`d52e56be`; inspirations=`acd4a731`, `e161f364`

## Why this mutation
The signal structure is refined to address the high turnover and low RankIC issues by replacing the unstable raw division by Amihud with a robust ZSCORE-based interaction and adding an intraday range filter to the overnight gap signal. These changes improve signal stationarity and incorporate the required macro-context through a Brent oil return filter to modulate momentum intensity.

## Insights used
- The signal has low RankIC (0.001) and high turnover (36.1), causing the turnover regularizer to erode fitness. Current signal horizon is too short-term despite 60-day smoothing.
- Amihud liquidity as a denominator creates extreme outliers and instability. Replace the raw division by Amihud with a ZSCORE or RANK-based interaction to bound the impact of liquidity spikes.
- The overnight gap signal uses simple scaling. Introduce an interaction with intraday range (High-Low) to detect overnight vs intraday regime shifts, as mandated by the instructions.

## Concrete changes from the parent
1. **Replaced the raw Amihud division with a ZSCORE interaction to stabilize signal distribution.** — Raw division by liquidity metrics creates extreme outliers when turnover is low; ZSCORE normalization bounds these outliers, leading to more robust cross-sectional ranks and lower turnover regularizer drag.
2. **Incorporated an intraday range (High-Low) filter and Brent oil return macro-multiplier in the momentum component.** — Conditioning momentum on intraday range and macro-context (Brent) helps identify regime-specific alpha, making the factor more adaptive to macro variables and reducing overfitting to simple price returns.

