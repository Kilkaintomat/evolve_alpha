# Factor `a0fe1db4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5537adcb`; explore=`aeb8a2c9`; inspirations=`ab78e288`, `f4858cd6`

## Why this mutation
I am synthesizing the high-turnover volume signal with a macro-filtered price-volume trend mechanism to improve information persistence. By integrating Brent-beta residualization and EMA smoothing, I am addressing the excessive turnover cost and low rank IC identified in the parent programs while retaining the structural macro-anchor.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_tuning][harmful][high]
- [parameter_optimization][rigid][medium]

## Concrete changes from the parent
1. **Integrated long-horizon EMA smoothing (60 days) to reduce signal churn and transaction costs.** — High turnover (219.6) was severely penalizing fitness in the parent; smoothing ensures rank autocorrelation stays >= 0.9, drastically reducing the turnover regularizer.
2. **Incorporated Brent-beta residualization to transform volume-based signals into macro-aware alpha.** — Residualizing against macro drivers like Brent improves beta-neutral performance (B2_net_pnl), aligning with the need for idiosyncratic stock skill.
3. **Combined short-term volume RSI (10d) with 60d price-volume correlation trend.** — The pure volume signal had low Rank IC; mixing it with price-volume interaction captures more robust alpha and broadens the mechanism's predictive horizon.

