# Factor `7b2e2332` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a4408bd`; explore=`57543a8e`; inspirations=`72be62d8`, `c378ab0c`

## Why this mutation
I am addressing the high turnover and noise issues in the parent by implementing a more stable, friction-based microstructure signal (Amihud) while expanding the smoothing window. The transition to an additive structure removes the harmful inflation of noisy volume signals.

## Insights used
- The signal_turnover_ann (20.6) is double the desired threshold of 10x, leading to an unnecessarily high turnover_reg (0.052). Reduce the 90-bar EMA smoothing window to balance turnover with decay.
- Introduce Amihud illiquidity (abs(ret)/value) as a cross-sectional signal to exploit microstructure frictions, as the current model lacks a direct friction-based ranker.

## Concrete changes from the parent
1. **Introduced Amihud-style illiquidity (abs(ret)/value) as a new alpha component to capture microstructure frictions.** — Adding a friction-based signal diversifies the alpha source, moving away from purely volume-pressure dependencies which were prone to churn.
2. **Increased EMA smoothing window from 90 to 120 bars to reduce signal churn.** — Increasing the smoothing window directly targets the high turnover_reg, forcing the ranking to be more persistent and reducing the transaction costs of the long-only book.
3. **Switched from multiplicative interaction (pressure * volume) to additive ZSCORE components.** — Multiplicative interactions between noisy microstructure metrics often amplify outliers; additive components provide more robust stability in cross-sectional ranking.

