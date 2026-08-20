# Factor `3e26f1ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2d9b0ded`; explore=`eac8043b`; inspirations=`a701c9bd`, `f34ac6b2`

## Why this mutation
I am replacing the unstable multiplicative signal interaction with an additive combination of Z-scored components to improve cross-sectional stability. I also extend the smoothing windows and introduce a volatility-of-volatility filter to address high turnover and noise identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][fragile][medium]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Replaced multiplicative signal combination with an additive Z-score based blending.** — Multiplicative interactions between noisy microstructure signals often amplify outliers; additive Z-score blending provides a more robust cross-sectional signal that preserves the relative ranking order.
2. **Increased EMA/Rolling smoothing windows from 126 to 252 bars.** — Longer smoothing windows stabilize signals against transient microstructure noise, effectively reducing turnover and better aligning with the target 0.9+ rank autocorrelation.
3. **Introduced a volatility-of-volatility filter for liquidity normalization.** — Normalizing liquidity measures by a range-based volatility trend helps differentiate genuine liquidity pressure from regime-driven volatility, improving signal quality in diverse market conditions.

