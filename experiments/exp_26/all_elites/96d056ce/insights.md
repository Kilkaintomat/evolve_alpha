# Factor `96d056ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`08b9a653`; explore=`edb3723a`; inspirations=`6ac45ba5`, `766924ba`

## Why this mutation
The model preserves the successful, low-turnover microstructure momentum from the first parent while introducing a regime-aware gating mechanism and an adaptive liquidity interaction to address the second parent's failure in turnover management and IC decay. By combining rank-based smoothing with a volatility-weighted residual spread, we aim to stabilize the signal and improve consistent beta-residual performance.

## Insights used
- Current signal turnover of 16.0 is too high; the 60-bar EMA smoothing is insufficient. Reduce churn by incorporating a rank-based decay or increasing the EMA window to 120-250 to favor persistent anomalies.
- The factor relies on simple EMA(5) for gap and drift. Given the low IC decay (2.5 bars), replace short-window EMAs with a decay-linear or adaptive window function to improve information persistence.
- The Corwin-Schultz spread estimator is currently static. Incorporate a rolling interaction with the ratio of volume to shares outstanding (turnover) to better capture intraday liquidity shocks and microstructure frictions.

## Concrete changes from the parent
1. **Transitioned to a longer-term decay-linear smoothing (250 bars) combined with a rank-based residual cross-sectional operator.** — To directly address the high churn and poor signal persistence observed in recent lineages, replacing short-window EMAs with an expansive 250-day decay-linear filter forces the factor to capture structural anomalies rather than noise.
2. **Integrated an adaptive liquidity-to-turnover ratio interaction into the microstructure signal.** — By scaling the Corwin-Schultz friction estimate by the relative turnover velocity, the signal dynamically discounts liquidity shocks that are transitory (high turnover) vs persistent (low turnover), aiding in beta-neutral book stability.
3. **Introduced a regime-aware gating modifier based on lagged market volatility.** — To prevent the factor from firing in regime-change environments where momentum signals often invert, we modulate the final factor sign by the inverse of the trailing market volatility, ensuring alignment with stable phases.

