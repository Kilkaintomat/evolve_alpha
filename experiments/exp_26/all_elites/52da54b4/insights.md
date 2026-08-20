# Factor `52da54b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`92e952aa`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `833eb758`

## Why this mutation
The current factor suffers from extreme signal churn (turnover_ann=261.1) and inconsistent performance. By applying a stronger EMA-based smoothing to the components and incorporating a robust volatility dampener, we aim to stabilize the ranking and reduce execution costs while preserving the strong information content observed in the ICIR metrics.

## Insights used
- High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- Replace the simple 20-day volatility scaling (TS_STD) with a longer-term risk measure (e.g., 60-day) to prevent the alpha from being dominated by transient volatility spikes.

## Concrete changes from the parent
1. **Increased signal smoothing consistency by using a 60-day EMA across primary components.** — High churn was identified as the primary source of turnover regularizer penalties; increasing the EMA window from 30 to 60 days directly addresses this by damping noise-driven rank flips.
2. **Replaced short-term volatility scaling with a 60-day window and added a floor to volatility estimation.** — Short-term volatility spikes were destabilizing the signal; a 60-day window provides a more persistent regime context, helping the factor maintain a more stable view of expected returns.

