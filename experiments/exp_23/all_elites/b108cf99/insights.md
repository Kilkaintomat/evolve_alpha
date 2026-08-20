# Factor `b108cf99` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`691f2b36`; explore=`e1fdc0ed`; inspirations=`06c098c4`, `19f9d0d6`

## Why this mutation
I introduced an overnight-intraday decomposition signal to capture gap risk and transitioned to a signed-power transformation to mitigate outlier sensitivity, directly addressing the identified signal turnover and Martin-recency issues. By incorporating a rolling 5-day mean of VWAP divergence, I also reduced noise in the microstructure component, fostering a more stable and less style-correlated signal.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_expansion][beneficial][high]
- [cross_sectional_logic][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an overnight-intraday decomposition signal: (Open/Close_prev) vs (Close/Open).** — Overnight gaps often represent distinct risk regimes compared to intraday momentum. Explicitly separating these allows the factor to differentiate between overnight news-driven moves and intraday price pressure, diversifying the alpha mechanism.
2. **Replaced the raw VWAP divergence with a 5-day rolling mean and applied SIGNEDPOWER(x, 0.5) to the final signal.** — Smoothing the VWAP divergence reduces the high-frequency churn that contributes to the turnover penalty. The signed-power transformation dampens the influence of extreme cross-sectional outliers, improving the Martin ratio and signal stability.

