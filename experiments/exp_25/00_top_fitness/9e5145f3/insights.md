# Factor `9e5145f3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9b2cbdbe`; explore=`ff03e8ee`; inspirations=`48c1b8c5`, `13fd886f`

## Why this mutation
The previous mechanism suffered from high turnover and sensitivity to noise. This mutation replaces raw additive signal blending with ZSCORE normalization for each component and introduces an asymmetric liquidity-risk filter to suppress high-churn signals, aimed at improving the RankICIR and Martin ratio.

## Insights used
- The current signal uses a 60-day DECAYLINEAR to achieve high stability (autocorr 0.968). While stable, this likely sacrifices sensitivity; explore shorter windows for the raw components to capture more alpha without inducing excessive churn.
- The signal uses (intraday_pressure + gap). These components have different scales. Apply a ZSCORE or individual normalization to these legs before summation to ensure the Overnight Gap does not dominate disproportionately.
- The turnover (39.2) is high for a 'slow' ranking. Introduce a volatility-adjustment or a liquidity-risk factor (e.g., Amihud ratio) to filter out names with unstable liquidity, reducing unnecessary churn in the ranking.

## Concrete changes from the parent
1. **Normalized signal components using ZSCORE before additive blending.** — Different signal legs like intraday pressure and gaps have vastly different scales. Z-scoring them ensures that no single component dominates the cross-sectional ranking due to scale differences rather than signal conviction.
2. **Added a liquidity-stability filter based on rolling volume thresholds.** — High-turnover signals often originate from illiquid names that move erratically. By penalizing or filtering names with highly unstable volume (measured via rolling coefficient of variation), we improve the Martin ratio by reducing trade impact costs.

