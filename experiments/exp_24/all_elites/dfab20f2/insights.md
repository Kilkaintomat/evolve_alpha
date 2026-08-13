# Factor `dfab20f2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`86ac325a`; explore=`9d9b51f8`; inspirations=`619733cd`, `a1bf802e`

## Why this mutation
This mutation improves signal reactivity by shortening the beta-residual estimation and volatility scaling windows, addressing the sluggish behavior identified in the lineage. By incorporating an overnight-intraday decomposition, we explicitly capture microstructure alpha that was previously ignored, balancing the proven stability of the current mechanism with targeted responsiveness enhancements.

## Insights used
- strategy_mutation[harmful][high]: Factor displays extreme rank autocorrelation (0.998) and a long information decay (40 bars). The mechanism is too sluggish; reduce DECAYLINEAR window from 60 to 20 to capture faster regime pivots.
- new_mechanism[beneficial][high]: Introduce overnight/intraday split: calculate the return gap (open/prev-close) versus the intraday return (close/open). The existing model ignores overnight information, which is a significant alpha source.
- policy_bias_optimization[fragile][medium]: The beta-neutral component uses a massive 252-day REGBETA. This is essentially long-term momentum. Switch to a 60-day window to better align with the recency-weighted fitness metric.

## Concrete changes from the parent
1. **Reduced lookback windows for beta neutralization and volatility scaling to increase signal responsiveness; moved from 252/120-day windows to 60/20-day windows.** — Longer windows effectively dampening regimes, but contribute to signal sluggishness. Shorter windows allow the factor to adapt faster to recent market shifts, which is critical for maximizing recency-weighted fitness.
2. **Integrated an overnight-intraday return decomposition to capture information leakage.** — Market behavior often diverges between overnight gaps and intraday trading; capturing both separately provides a more complete microstructure picture and adds a new source of uncorrelated alpha.

