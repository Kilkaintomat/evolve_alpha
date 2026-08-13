# Factor `67cfdaa0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e82c018f`; explore=`b33ba2bc`; inspirations=`af7c81a8`, `29085994`

## Why this mutation
I synthesized the price-volume interplay mechanism from Parent 1 with the stability-focused turnover reduction and volatility-scaling insights to create a more robust factor. By incorporating turnover-relative weighting and parkinson-range normalization, the signal targets persistent structural alpha while penalizing high-churn, volatile components.

## Insights used
- [turnover_reduction]
- [parameter_tuning]
- [strategy_mutation]
- [performance_analysis]

## Concrete changes from the parent
1. **Implemented a liquidity-scaled price momentum signal using long-horizon moving averages.** — Extending windows to 20-40 bars and incorporating volume weighting reduces signal noise and dampens the turnover penalty, addressing the high IC decay observed in short-horizon models.
2. **Added volatility normalization using the Parkinson range (High/Low) divisor.** — Normalizing by range-based volatility penalizes speculative, high-volatility spikes that contributed to poor Martin ratios and inconsistent sub-window performance.

