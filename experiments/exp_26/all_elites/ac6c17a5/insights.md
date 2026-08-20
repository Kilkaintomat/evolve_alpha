# Factor `ac6c17a5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`51d455c9`; explore=`455ac800`; inspirations=`d762a51a`, `4f3dfe47`

## Why this mutation
This mutation targets the excessive turnover and decay issues identified in the parent by introducing a multi-scale signal decomposition. By replacing the brittle 60-day EMA with a dual-span approach (fast reaction + slow trend) and incorporating a Parkinson-range volatility normalization, the mechanism better adapts to microstructure frictions while maintaining stability.

## Insights used
- turnover_optimization
- signal_integration
- parameter_tuning

## Concrete changes from the parent
1. **Implemented a dual-span signal decomposition (5-day Delta interaction) added to a structural 60-day EMA trend to capture both short-term microstructure frictions and medium-term liquidity regimes.** — Decoupling short-term reaction from medium-term trend reduces the signal's dependence on singular long-window averages, addressing the high signal turnover while maintaining predictive persistence.
2. **Added Parkinson-range volatility normalization to the microstructure components to replace raw Z-score accumulation.** — Normalizing by the true intraday range filters out volatility-driven noise, increasing the informativeness of the liquidity and gap metrics in regimes where price dispersion is high.

