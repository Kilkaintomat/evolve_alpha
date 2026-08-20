# Factor `662b8cd1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`45df1928`; explore=`b7ab7713`; inspirations=`64e2198e`, `16849486`

## Why this mutation
The signal was over-smoothing with a 60-bar EMA and suffering from linear interaction bias. By switching to a 30-bar EMA and introducing SIGNEDPOWER to amplify non-linear flow conviction, we aim to strike a better balance between signal responsiveness and the structural regularizer penalty.

## Insights used
- The signal_turnover_ann (44.3) is too high, leading to a significant turnover_reg (0.111). Reducing the EMA span or introducing a non-linear decay can improve the fitness by lowering costs.
- The combination logic (vwap_pressure + gap) * flow_conviction is linear. Interaction effects of these components are likely non-linear; consider using SIGNEDPOWER or rank-based interaction to capture tail behavior better.
- The fitness_core (-0.398) is negative, indicating that the raw alpha signal is misaligned with beta-residual returns. The weighting of gap versus vwap_pressure requires re-balancing to improve directional consistency.

## Concrete changes from the parent
1. **Reduced the EMA smoothing span and applied SIGNEDPOWER to the flow conviction signal.** — Reducing smoothing from 60 to 30 restores responsiveness to microstructure shifts, while SIGNEDPOWER(..., 2) emphasizes high-conviction flow environments, addressing the negative fitness core.
2. **Re-balanced the composite alpha components by adjusting weights.** — Increasing the relative weight of the overnight gap component helps improve directional consistency with beta-residual returns, which were previously misaligned.

