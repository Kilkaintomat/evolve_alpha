# Factor `6b165b8f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`0e908435`; inspirations=`f409f5c4`, `130b06e1`

## Why this mutation
I addressed the turnover bottleneck by replacing the binary logic with a continuous ZSCORE-based gradient and smoothed the signal using a 10-bar EMA to improve rank autocorrelation. I incorporated intraday VWAP-to-close deviation to capture microstructure mean-reversion, reducing the reliance on pure price momentum and improving beta-neutrality.

## Insights used
- turnover_reduction
- mechanism_design
- new_mechanism

## Concrete changes from the parent
1. **Replaced binary logic with a continuous ZSCORE-normalized difference between price-volume components and applied EMA smoothing.** — Binary logic creates high-frequency churn and lacks cross-sectional nuance. A continuous ZSCORE provides a gradient that stabilizes rankings, while EMA smoothing reduces the high turnover penalty observed in the parent.
2. **Incorporated a VWAP-to-close relative deviation feature.** — This microstructure feature captures intraday price pressure and mean-reversion, which is more robust to regime shifts than simple price-gap momentum and diversifies the style correlation.

