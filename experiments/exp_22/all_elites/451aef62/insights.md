# Factor `451aef62` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1232d049`; explore=`ad7dcd5f`; inspirations=`513bb5ac`, `999d9ee1`

## Why this mutation
I am introducing a robust microstructure-based liquidity anomaly and a non-linear volume-trend component to improve signal persistence and reduce noise. These structural changes, combined with a smoother macro-regime interaction, aim to improve the inconsistent martin_recency (-2.985) and turnover-related fitness drag observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][high]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Integrated Corwin-Schultz liquidity spread proxy (EMA of log ratio of High/Low) as a structural friction penalty.** — High turnover often stems from noisy volume-based signals; adding a structural liquidity friction proxy forces the ranking away from illiquid coins/stocks, improving signal quality and reducing the need for aggressive smoothing.
2. **Replaced binary macro signal (np.sign on 126d diff) with a tanh-smoothed trend intensity factor.** — Binary regime indicators often induce sharp ranking shifts (turnover spikes). A smoothed tanh interaction allows the factor to adapt gradually to macro shifts, enhancing persistence.
3. **Normalized raw signal components by cross-sectional ranking before blending.** — Standardizing inputs to a uniform rank space before ensemble construction prevents outliers in raw volatility or volume data from disproportionately skewing the cross-sectional ordering.

