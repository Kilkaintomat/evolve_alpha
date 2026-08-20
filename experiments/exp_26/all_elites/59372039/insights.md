# Factor `59372039` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5537adcb`; explore=`5631406f`; inspirations=`ab78e288`, `d32338cc`

## Why this mutation
I am combining the structural Brent-beta macro-alignment from the high-performing parent with a new mean-reversion component and improved volatility scaling. This addresses the low Rank IC and inconsistent recency performance by introducing regime-sensitive, adaptive mechanisms.

## Insights used
- The Brent-beta integration is a unique structural anchor. Introduce a regime-dependent multiplier (e.g., SIGN(TS_MEAN(brent, 20))) to dynamically flip the beta-exposure based on oil price trends.
- The current alpha is purely trend-following using Brent beta. Add a mean-reversion component (e.g., negative short-term return reversal) to compete with the crowding in momentum-style factors.
- Poor recency-weighted Martin ratio (-4.461) suggests the factor's performance is inconsistent across time. Incorporate a rolling Calmar ratio-based filter to suppress entries during drawdown regimes.

## Concrete changes from the parent
1. **Introduced a regime-dependent Brent-beta multiplier using SIGN(TS_MEAN(brent_pct_change, 20)).** — This dynamically modulates the macro-exposure based on the current oil price regime, ensuring the factor adapts to changing market environments.
2. **Added a 5-day mean-reversion component as a negative return reversal factor.** — Diversifies the source of alpha by adding a short-term reversal signal that counterbalances the slower trend-following momentum.
3. **Applied a Calmar-based filter by scaling the factor by the ratio of trailing 60-day return to maximum drawdown (capped).** — This penalizes stocks in sustained drawdown regimes, improving the consistency and Martin ratio of the signal.

