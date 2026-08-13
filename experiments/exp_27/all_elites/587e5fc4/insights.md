# Factor `587e5fc4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ee71a4b`; explore=`e6bd35be`; inspirations=`731c41a7`, `ab7dba7b`

## Why this mutation
This mutation targets the turnover penalty issue by increasing temporal smoothing while introducing a liquidity-aware mechanism (Amihud ratio) to improve factor persistence. We replace the volatile lottery penalty with a more stable, normalized version and use ZSCORE to balance disparate mechanisms, directly addressing the rigid summation issue identified in the lineage.

## Insights used
- turnover_optimization
- cross_sectional_logic
- new_mechanism

## Concrete changes from the parent
1. **Replaced the short-window DECAYLINEAR(21) with a 60-bar EMA to improve signal persistence and reduce turnover.** — High turnover (67.3) was a primary source of fitness drag; longer-term temporal smoothing stabilizes the rank, reducing the turnover regularizer.
2. **Normalized all components (VWAP pressure, gap, liquidity) using ZSCORE before additive combination.** — Summing unnormalized components of different scales causes one to dominate; ZSCORE ensures each component has an equal cross-sectional impact.
3. **Added an Amihud-based liquidity factor as a secondary signal.** — Incorporating structural microstructure frictions as a distinct alpha input diversifies the signal against pure momentum/reversal styles.

