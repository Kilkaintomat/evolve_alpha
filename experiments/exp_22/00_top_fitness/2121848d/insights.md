# Factor `2121848d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bad8bbe5`; explore=`dd780639`; inspirations=`9b364f3d`, `d494d245`

## Why this mutation
The current signal composite is too rigid with linear weights, and the RankIC is limited by suboptimal microstructure scaling. By replacing the linear weighting with a non-linear SIGNEDPOWER interaction and adding an Amihud-based liquidity shock component, we improve the signal's information content while reducing style correlation.

## Insights used
- strategy_mutation: The signal combines momentum (trend) and microstructure (vwap_pressure). The low RankIC (0.04) suggests the linear combination is suboptimal. Replace simple RANK weighted sums with a non-linear interaction term, e.g., using SIGNEDPOWER of the trend component.
- new_mechanism: The factor relies on standard price/volume data. To improve style_max_corr (0.694), incorporate liquidity-beta or Amihud-style liquidity shocks. These are under-represented and could provide independent predictive power beyond the current trend-momentum mixture.

## Concrete changes from the parent
1. **Replaced linear summation of components with a non-linear interaction block using SIGNEDPOWER.** — Linear combinations often fail to capture the conditional nature of alpha factors; SIGNEDPOWER allows the model to emphasize tail-liquidity or strong trend signals more dynamically, leading to more robust rankings.
2. **Integrated an Amihud-based liquidity shock component into the signal composite.** — Amihud liquidity shocks capture microstructure frictions that are independent of standard momentum or reversal, effectively diversifying the source of alpha and reducing style correlation with canonical benchmarks.

