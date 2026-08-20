# Factor `6bc9d324` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`59ef498c`; explore=`1a71c15c`; inspirations=`775f0ce7`, `fcaca789`

## Why this mutation
The factor suffers from excessive stability (autocorrelation 0.997), causing a high signal turnover penalty relative to its IC decay rate. By replacing the rigid 60-day DECAYLINEAR with a more responsive 15-day window and integrating an intraday mean-reversion component (TS_RANK of returns), the factor will better capture short-term microstructure alpha while reducing the idle, slow-churn behavior that currently hampers fitness.

## Insights used
- Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- The overnight_gap logic (open_p/close.shift(1)-1) ignores intraday trend reversal. Integrate a daily return reversal component TS_RANK(ret, 5) to capture short-term mean reversion.

## Concrete changes from the parent
1. **Reduced temporal smoothing window and introduced short-term mean reversion; specifically, changed DECAYLINEAR window from 60 to 15 and added a 5-day return rank component.** — Reducing the smoothing window directly addresses the excessive autocorrelation and high turnover penalty. Adding a short-term mean reversion component (5-day return rank) provides a new, more active source of alpha that complements existing gap-based signals.
2. **Replaced the aggregate liquidity gate with a more granular rank-based Amihud filter.** — Improving the liquidity filter by using a more direct rank-based Amihud approach ensures that the signal is only active in names with sufficient liquidity, which is critical for the beta-neutral book's execution quality.

