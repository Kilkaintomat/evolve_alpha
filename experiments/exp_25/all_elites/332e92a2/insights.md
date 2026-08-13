# Factor `332e92a2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f216b10`; explore=`fabb53b6`; inspirations=`868c33a9`, `c3c2984d`

## Why this mutation
The model was too slow and struggled with turnover costs from simple EMA smoothing. I introduced a shorter, more responsive signal structure by decomposing gap-pressure into rank-based components and adding a 5-day return component to improve short-term drift detection.

## Insights used
- [strategy_mutation][harmful][high]: Factor is too slow (autocorr 0.992) and turnover is high (23.3). Need to reduce persistence by switching from long-window EMAs to shorter, more reactive signals or using DELTA-based momentum.
- [threshold_tuning][beneficial][medium]: The factor currently misses short-term drift. Add a 5-day return component (RET(5)) to capture short-term momentum which often complements reversal signals in the MOEX liquidity profile.
- [strategy_mutation][beneficial][medium]: The raw_factor is a simple difference. Try a non-linear combination: rank(gap) * rank(vwap_pressure) to emphasize stocks with extreme signals in both dimensions.

## Concrete changes from the parent
1. **Replaced slow EMA-based persistence with rank-based non-linear interaction and short-term drift components.** — High autocorrelation and turnover were dragging down fitness; by moving to a rank-based interaction (rank(gap) * rank(pressure)) and adding a 5-day momentum component, we increase sensitivity to idiosyncratic short-term inefficiencies without the turnover penalty of long-lag smoothing.
2. **Integrated short-term return momentum (5-day) into the alpha factor.** — Adding a 5-day return component helps the reversal signals differentiate between genuine mean-reversion and momentum-driven drift, which is a key driver for MOEX liquidity profiles.

