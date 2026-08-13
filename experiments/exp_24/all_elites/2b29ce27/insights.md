# Factor `2b29ce27` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e64dbcc5`; explore=`5bcf9b99`; inspirations=`9058fe78`, `e9551e30`

## Why this mutation
I am combining robust liquidity-risk features (Amihud) with improved path-quality measures to address the low RankIC of the parent, while simultaneously reducing signal turnover by extending the decay window and introducing a more reactive regime-filtering mechanism.

## Insights used
- turnover_optimization
- alpha_refining
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity risk component and a reactive Parkinson-volatility dampener to improve signal quality.** — Replacing the weak idiosyncratic return component with microstructure anomalies (like Amihud) captures liquidity-driven leakage that standard beta-neutral models miss, leading to higher RankIC.
2. **Transitioned to a more reactive volatility window (20 bars) and extended the smoothing decay window to a full 252-bar horizon.** — Shorter volatility windows allow for faster adjustment to structural regime shifts, while the longer decay window significantly optimizes turnover costs by smoothing out high-frequency noise.

