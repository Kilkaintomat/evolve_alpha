# Factor `f0f40716` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`86618b8a`; explore=`c3084ea9`; inspirations=`cad0125d`, `1a7a4e80`

## Why this mutation
I am introducing a multi-horizon signal blending mechanism to address the poor information decay and high drawdown. By combining a fast 20-day reversal component with a slow 120-day trend component, the model becomes more responsive to regime shifts while maintaining lower turnover.

## Insights used
- The 120-bar window is used across all components. Introduce a multi-horizon approach (e.g., blend 20-bar reversal with 120-bar trend) to improve signal decay (currently 34.6 bars).
- Liquidity filter uses exponential of negative Amihud. The negative sign is correct for liquidity, but the exponential mapping is extremely sensitive to outliers, potentially causing the low Martin ratio (-5.44). Try a rank-based robust mapping.

## Concrete changes from the parent
1. **Implemented a multi-horizon signal blending strategy by combining 20-day reversal and 120-day trend indicators.** — This addresses the signal lag and decay horizon issues identified in the lineage, allowing the model to capture both short-term mean reversion and long-term trend persistence without sacrificing stability.
2. **Replaced sensitive exponential Amihud mapping with robust cross-sectional ranking.** — The original exponential mapping caused extreme sensitivity to liquidity outliers, harming the drawdown profile. Ranking the liquidity factor ensures stability and consistent cross-sectional contribution.

