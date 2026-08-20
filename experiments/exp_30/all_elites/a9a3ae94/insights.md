# Factor `a9a3ae94` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ebbd9cde`; explore=`48bc6f91`; inspirations=`62137944`, `958ea781`

## Why this mutation
I am combining the liquidity-reversal mechanism from the parent with a new 'distance-to-high' momentum anchor to improve RankIC, while simultaneously increasing the smoothing window to 120 bars to aggressively reduce the high turnover that plagued previous generations. This balances the structural strength of the liquidity-volatility interplay with a longer-term momentum trend follower to stabilize the signal.

## Insights used
- The signal turnover (230.8) is excessive, severely penalizing fitness. Reduce the smoothing window or switch to an adaptive decaying weight to lower churn while maintaining signal persistence.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).
- Use a shorter, non-linear decay or a thresholded signal update to lock in positions longer and reduce execution churn.

## Concrete changes from the parent
1. **Increased signal smoothing horizon to 120 bars using DECAYLINEAR to stabilize position churn.** — High annual turnover was identified as a major fitness drag; extending the smoothing window directly mitigates this cost while preserving the signal's information persistence.
2. **Added a 'distance-to-high' momentum component (close / TS_MAX(high, 252)) as a secondary signal factor.** — Previous versions relied too heavily on short-term microstructure noise. Incorporating a longer-term trend/momentum anchor diversifies the signal source and improves RankIC stability.

