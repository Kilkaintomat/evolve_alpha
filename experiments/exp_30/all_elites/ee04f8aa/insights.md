# Factor `ee04f8aa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`0e908435`; inspirations=`f409f5c4`, `2e3ab6af`

## Why this mutation
This model blends the strong structural foundation of GTJA #187 with a continuous liquidity-based refinement inspired by Parent 2's price-volume interplay. By replacing the brittle binary comparison with a smooth, liquidity-weighted Z-score gradient, we improve rank stability, reduce excessive turnover, and align the signal with beta-residual performance.

## Insights used
- [turnover_reduction]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced binary boolean logic with a continuous Z-score cross-sectional ranking to provide gradient signal strength.** — Binary signals often lead to high turnover as names oscillate around the threshold. Continuous ranking allows the model to prioritize stronger signals, reducing unnecessary churn and improving the rank correlation consistency.
2. **Incorporated liquidity-weighted price momentum using the ratio of daily turnover to 20-bar median volume.** — Combining momentum with liquidity-beta anomalies helps identify stocks with genuine price-discovery trends versus noise, which stabilizes the beta-neutral book performance.
3. **Integrated overnight gap (open vs. prior close) into the momentum signal with a 10-bar smoothing window.** — Overnight gaps often contain different information than intraday session returns. Using a shorter 10-bar window provides a faster reaction to regime shifts while maintaining sufficient autocorrelation to lower turnover costs.

