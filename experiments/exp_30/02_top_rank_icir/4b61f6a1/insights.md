# Factor `4b61f6a1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`130b06e1`; explore=`769bd7b3`; inspirations=`82579af3`, `0ab675f1`

## Why this mutation
The previous factors relied on high-churn, price-only cumulative metrics that failed to capture persistent microstructure anomalies. This new factor implements a liquidity-conditioned price-volume interplay mechanism, specifically comparing intraday price pressure (Close/VWAP) to historical turnover, which is structurally more stable and less prone to the identified turnover penalties.

## Insights used
- [turnover_reduction]
- [mechanism_shift]
- [style_diversification]

## Concrete changes from the parent
1. **Replaced cumulative price transforms with a liquidity-conditioned price-volume interaction factor, specifically the cross-sectional ranking of (Close/VWAP - 1) modulated by the z-score of relative turnover.** — Moving to a price-volume interplay (VWAP-pressure) reduces signal noise compared to cumulative price derivatives and lowers turnover, directly addressing the high-churn failure modes observed in the parent factors.

