# Factor `2c0f9d0e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`40f5d631`; explore=`011484b2`; inspirations=`174630f9`, `eaa1a380`

## Why this mutation
I am shifting the momentum mechanism from price-only to a microstructure-informed signal by incorporating the overnight gap and Parkinson volatility range to penalize low-quality moves. To address high turnover, I am replacing the simple 60-day volume average with a smoother, rank-bounded liquidity proxy, aligning with the goal of improving the Martin ratio and reducing crowding.

## Insights used
- mechanism_expansion
- volatility_scaling
- turnover_optimization

## Concrete changes from the parent
1. **Incorporated overnight-to-intraday gap decomposition and Parkinson volatility range scaling.** — Separating the overnight jump from intraday moves provides a stronger signal for mean reversion, while scaling by Parkinson volatility filters out high-noise, low-quality price action.
2. **Replaced raw abnormal volume with a rank-bounded liquidity normalization.** — Bounding the influence of volume spikes prevents extreme outliers from dominating the factor, reducing unnecessary turnover and making the signal more robust cross-sectionally.

