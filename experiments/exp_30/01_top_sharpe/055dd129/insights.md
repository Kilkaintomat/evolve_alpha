# Factor `055dd129` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e01d99ff`; explore=`6fdaac26`; inspirations=`88afc093`, `63cc1482`

## Why this mutation
This mutation preserves the beta-neutral logic of Parent 1 while addressing the severe turnover and liquidity noise identified in the insights. By replacing the raw turnover normalization with a stable, rank-based liquidity metric and introducing a decay-based smoothing mechanism, we aim to lower signal churn and improve the information horizon.

## Insights used
- turnover_optimization
- liquidity_normalization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-volatility volume-based normalization with a ranked liquidity proxy.** — Dividing by raw volume creates extreme noise in the ranking; using a ranked metric ensures the signal remains robust across different market regimes and liquidity states.
2. **Integrated an EMA-based decay mechanism to the input signal to reduce rank turnover.** — The original model had excessive turnover; smoothing the input features with EMA reduces the sensitivity to day-to-day noise, stabilizing the ranking and reducing turnover penalties.

