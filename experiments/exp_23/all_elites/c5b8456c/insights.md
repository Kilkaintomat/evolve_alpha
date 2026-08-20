# Factor `c5b8456c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12539f1a`; explore=`d73067c4`; inspirations=`344fed6a`, `b5ca8251`

## Why this mutation
This evolution combines a new mechanism (volume-price correlation to capture liquidity pressure) with targeted refinement of existing gates to improve both signal persistence and coverage. By reducing the smoothing window and softening the liquidity gate, we address both the high autocorrelation and the restricted coverage identified in the lineage.

## Insights used
- strategy_mutation: Improve selection_pnl by adding a volume-price correlation component (e.g., CORR(ret, volume, 20)).
- policy_bias_optimization: Factor autocorrelation (0.965) is excessive, leading to higher style crowding. Reducing the 21-bar DECAYLINEAR smoothing window would lower autocorrelation.
- threshold_tuning: The 5.0 intensity in the liq_gate creates a binary-like cliff in coverage. Replacing the sigmoid with a softer linear scaling or Z-score normalization will smooth cross-sectional transitions and improve coverage stability.

## Concrete changes from the parent
1. **Integration of a volume-price correlation signal to capture liquidity-driven price pressure.** — Added CORR(ret, volume, 20) as an independent alpha component to capture institutional flow dynamics, which differentiates this mechanism from pure momentum-reversal blends.
2. **Reduction of signal smoothing window and relaxation of liquidity gate intensity.** — Decreased the final decay window from 21 to 15 bars to reduce autocorrelation and increased liquidity gate sensitivity from 5.0 to 3.0 to expand coverage and improve responsiveness.

