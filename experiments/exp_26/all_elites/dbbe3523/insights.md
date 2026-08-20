# Factor `dbbe3523` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`4ec097d3`; explore=`f307dbc2`; inspirations=`60eaaf9c`, `3fcd40dc`

## Why this mutation
I am integrating a macro-trend filter (Brent oil) to provide regime-based alpha conditioning while simultaneously reverting the sign of the pressure-trend signal, which empirical IC data identifies as inversely correlated. By shortening the DECAYLINEAR window, I regain the responsiveness needed for beta-neutral performance without incurring excessive turnover.

## Insights used
- The current IC is negative (-0.009), suggesting the signal components (-RANK(pressure) + RANK(trend)) are inversely correlated to forward returns. Flipping the sign of the raw_signal may immediately improve fitness.
- Integrating a trend-regime filter using USDRUB or Brent price changes (e.g., trend_filter = SIGN(DELTA(brent, 20))) would allow for conditional alpha execution.
- Reducing the DECAYLINEAR window from 40 to 10-15 will increase responsiveness to alpha signals without violating the turnover constraint.

## Concrete changes from the parent
1. **Sign-flipping raw alpha components and incorporating a macro-regime trend filter.** — Flipping the raw signal sign addresses the negative IC observed in historical performance, while the Brent-trend filter allows the model to scale active positions based on macro-regime alignment.
2. **Reduced DECAYLINEAR smoothing window from 40 to 15.** — This increases signal responsiveness to capture short-term alpha anomalies, addressing the excessive smoothness and low IC decay observed in lineage data.

