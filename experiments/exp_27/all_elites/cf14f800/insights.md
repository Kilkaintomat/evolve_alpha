# Factor `cf14f800` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01b29d01`; explore=`5bfdf648`; inspirations=`a85a3af2`, `da8195dc`

## Why this mutation
This mutation preserves the robust reversal logic of Parent 1 while replacing the noisy 230-bar correlation with a liquidity-aware price-volume interaction mechanism. By focusing on VWAP-deviation and volume-weighted turnover, we aim to reduce the annual turnover penalty and align the signal horizon with the 14.5-bar decay, moving away from high-correlation regimes toward microstructure-based predictions.

## Insights used
- mechanism_design
- strategy_mutation
- turnover_optimization

## Concrete changes from the parent
1. **Replaced the long-window correlation component with a VWAP-based price deviation and volume-weighted turnover metric.** — The 230-bar correlation in the parent was overly sensitive and caused excessive turnover/regularization penalties. VWAP-deviation captures intraday price pressure more efficiently, which is better aligned with the observed information decay.
2. **Applied ZSCORE normalization across both signal components to stabilize cross-sectional distribution and reduce ranking noise.** — ZSCORE regularization ensures that components with different magnitudes do not disproportionately affect the cross-sectional ranking, leading to more stable rank-autocorrelation and improved signal consistency.

