# Factor `d33b08fe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5f5de88a`; explore=`735c735f`; inspirations=`efd33ac7`, `324bc5c7`

## Why this mutation
The signal turnover is currently too high due to the 25-day EMA. By increasing the EMA span to 60 days, we dramatically reduce churn. I also incorporated a volatility-managed filter to suppress signals during high-volatility regimes, addressing the Martin recency instability.

## Insights used
- High factor_autocorr_raw (0.953) is excellent for minimizing turnover, but signal_turnover_ann (55.1) is inefficient. Increase EMA span significantly beyond 25 to reduce churn and improve fitness.
- The current alpha lacks a risk-adjusted momentum component. Introduce a decay-weighted residual return (past 20-60 days) to complement the short-term VWAP pressure and gap signals.
- The martin_recency (-1.809) is weak, signaling unstable risk-adjusted performance. Implement a volatility-managed filter using TS_STD to suppress signals during high-volatility regimes.

## Concrete changes from the parent
1. **Increased EMA span from 25 to 60 days.** — Reducing signal churn is crucial for minimizing turnover costs and aligning the strategy with the <10x annual turnover target for beta-neutral books.
2. **Added volatility-managed signal suppression using TS_STD.** — Suppressing signals during periods of high price dispersion improves the stability of the alpha and helps correct the weak Martin recency score.
3. **Incorporated a decay-weighted momentum component using DECAYLINEAR.** — Adding a trend component to the microstructure signals (VWAP pressure/gaps) provides a persistent anchor for the alpha, improving the signal-to-noise ratio.

