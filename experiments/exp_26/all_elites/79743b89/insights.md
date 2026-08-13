# Factor `79743b89` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cb7f027f`; explore=`bee5edcc`; inspirations=`45637f83`, `38133570`

## Why this mutation
The signal turnover is currently too high (199.7), causing excessive friction costs. By increasing the smoothing of the trend component and introducing a non-linear volatility dampener (power-gated Parkinson range), we expect to increase the signal holding period and improve risk-adjusted returns (Martin recency).

## Insights used
- turnover_optimization
- mechanism_expansion
- volatility_scaling

## Concrete changes from the parent
1. **Increased trend momentum smoothing and introduced an overnight gap component.** — Replacing a short-window (60-day) EMA with a longer-window (120-day) DECAYLINEAR trend reduces signal churn, while adding an overnight gap component (Open vs Close_prev) captures the distinct intraday-vs-overnight anomaly characteristic to the MOEX cross-section.
2. **Applied a non-linear power transform (power=2) to the Parkinson volatility gate.** — The original linear gate failed to sufficiently penalize high-volatility names that degrade Sharpe and Martin ratios; squaring the gate sharpens the penalty for idiosyncratic risk, prioritizing stable, high-conviction trends.

