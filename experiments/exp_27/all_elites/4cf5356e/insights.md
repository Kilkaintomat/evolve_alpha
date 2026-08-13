# Factor `4cf5356e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01b29d01`; explore=`5bfdf648`; inspirations=`a85a3af2`, `c2c04350`

## Why this mutation
This model blends the momentum-reversal mechanism from Parent 1 with a liquidity-aware microstructure component (Amihud-style volume-price interaction) to improve signal diversity and reduce turnover. By replacing the noisy 230-day correlation window with a volume-weighted price deviation, the factor targets microstructure frictions and increases the informational decay horizon.

## Insights used
- [mechanism_design][harmful][high]
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Replaced long-window price-vwap correlation with a volume-weighted return interaction metric (Amihud-style liquidity proxy).** — High-turnover signals often stem from noise-heavy, long-lag correlations. Using a shorter, volume-weighted price deviation improves the signal-to-noise ratio and aligns with microstructure frictions, reducing unnecessary rank churn.
2. **Integrated a normalized return-to-turnover ratio to measure price impact per unit of flow.** — Adding volume-based price impact measures captures liquidity risk, which acts as a robust anomaly independent of simple momentum, improving the niche score and reducing style correlation with crowding clusters.

