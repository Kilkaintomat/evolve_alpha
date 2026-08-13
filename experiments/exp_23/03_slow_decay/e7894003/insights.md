# Factor `e7894003` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28d7400d`; explore=`0b0f0fe0`; inspirations=`775da7c4`, `e9672d33`

## Why this mutation
This model blends the volatility-conditioning of Parent 1 with the volume-liquidity mechanism suggested by insights to replace the fragile squared terms. It incorporates a volume-price interplay to create a more robust, liquidity-aware alpha factor, while using decay functions to manage signal persistence and turnover.

## Insights used
- [mechanism_expansion][beneficial][high]
- [policy_bias_reduction][beneficial][medium]
- [threshold_tuning][rigid][low]

## Concrete changes from the parent
1. **Integrated a liquidity-adjusted price momentum term by multiplying price relative position with volume turnover.** — Conditioning price trends by volume-based liquidity (turnover) improves factor robustness by de-weighting noise, a transferrable pattern for microstructure signals.
2. **Replaced squared price terms with a linear decay-smoothed rank to reduce outliers.** — Squared terms in volatility regimes create extreme rank dominance that hurts stability; smoothing via DECAYLINEAR and using rank-based scaling improves cross-sectional consistency.

