# Factor `4f08f7e3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`08b9a653`; explore=`0675fa0f`; inspirations=`6ac45ba5`, `edb3723a`

## Why this mutation
The previous implementation failed due to excessive signal turnover and lack of cross-sectional discrimination. This version introduces a Rank-based normalization of liquidity-adjusted microstructure frictions and shifts to a longer-window decay to stabilize the signal, addressing the high turnover and low RankIC observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][harmful][high]
- [mechanism_design][fragile][high]

## Concrete changes from the parent
1. **Replaced high-volatility raw microstructure components with rank-normalized metrics.** — Ranking ensures that outliers in price-volume data do not dominate the alpha, which was previously causing excessive churn and poor cross-sectional IC.
2. **Transitioned from short-term EMAs to a longer DECAYLINEAR(60) window.** — The lineage showed that signal turnover was excessively high (54.8). Longer decay windows stabilize the signal, reduce turnover regularizer penalty, and align with more persistent anomalies.
3. **Implemented volume-price flow interaction using rank-based conviction.** — Shifting to a conviction-based mechanism (interaction of volume and return correlation) helps isolate meaningful price action from noise, addressing the observed low RankIC.

