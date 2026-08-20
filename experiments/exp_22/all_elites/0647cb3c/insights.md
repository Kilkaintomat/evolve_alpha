# Factor `0647cb3c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4d17db06`; explore=`79eca52a`; inspirations=`bb5947ca`, `49183919`

## Why this mutation
Increased the signal decay window and incorporated exogenous USDRUB macro-context to improve signal persistence and regime-awareness, directly addressing high turnover and low Martin ratio insights.

## Insights used
- The signal turnover (75.8) is high relative to the rank autocorrelation (0.925). The DECAYLINEAR(8) window is too short, causing high transaction costs. Increase decay window to 20-30 to stabilize.
- The Martin ratio (-4.99) indicates poor risk-adjusted performance consistency. Current composite signal aggregates components linearly; consider multiplicative weighting or non-linear thresholds to improve tail performance.
- Mechanism expansion: Incorporate exogenous context fields like USDRUB or brent changes, as these macro-regimes significantly influence the MOEX market dynamics.

## Concrete changes from the parent
1. **Increased signal smoothing window from 8 to 60 bars.** — Extending the DECAYLINEAR window directly mitigates the high signal turnover identified in the lineage, promoting lower churn and improving the net fitness after turnover regularizer costs.
2. **Integrated USDRUB return as a macro-regime dampener.** — MOEX stocks are sensitive to currency fluctuations; using USDRUB daily changes helps modulate the signal based on the broader ruble macro-regime, aiding in overall signal robustness.
3. **Replaced linear summation with rank-based normalization for all signal components.** — Standardizing components via RANK ensures each feature contributes equally to the final composite, preventing outlier components from dominating the signal and improving tail performance.

