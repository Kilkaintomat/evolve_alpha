# Factor `b6b051f3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ab7dba7b`; explore=`eba40f2d`; inspirations=`81ec65e2`, `789d4dd6`

## Why this mutation
The existing factor shows strong persistence (low turnover) but suffers from lag, as indicated by the 40-bar decay horizon. By introducing a cross-sectional liquidity-beta interaction and reducing the smoothing window, this mutation increases short-term responsiveness while maintaining the structural stability of the liquidity-weighted momentum mechanism.

## Insights used
- [signal_decay][harmful][high]
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 40 to 22 and introduced a 20-day liquidity-beta interaction.** — Reducing the EMA window addresses excessive signal lag, while adding a liquidity-beta interaction captures the structural anomaly of liquidity-provision demand without relying solely on price momentum.
2. **Standardized the final signal using a robust scaling approach.** — Replacing raw ZSCORE with a more stable cross-sectional normalization reduces the impact of extreme liquidity events, improving signal reliability across different market regimes.

