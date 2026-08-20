# Factor `0356081f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`458cd1b3`; explore=`03ef849f`; inspirations=`1a3ad880`, `b67cea1f`

## Why this mutation
I replaced the noisy Amihud liquidity penalty with a more stable Corwin-Schultz spread estimator to improve ranking quality while preserving the structural regime filter. Additionally, I introduced a responsive beta-neutralization window (60-day) and accelerated signal decay (30/90) to reduce turnover and align the signal horizon with intraday liquidity dynamics.

## Insights used
- The signal decay (252/120) is too slow for its alpha source, causing high turnover (47.6 vs <10 target) and bleeding fitness through costs. Shift to faster decay (e.g., 20/60) to improve signal timeliness.
- Replace the noisy Amihud ratio (abs_ret/value) with a Corwin-Schultz spread estimator to better capture microstructure cost dynamics and improve the cross-sectional ranking quality.
- Reduce REGBETA window to 60 days to make the beta-neutralization more responsive to recent shifts in stock risk profiles.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread estimator (60-bar) for microstructure cost proxy.** — Replacing the noisy Amihud ratio with an HL-based spread estimator provides a cleaner signal of illiquidity risk, reducing noise in the cross-sectional ranking while improving robustness against transient volume spikes.
2. **Reduced REGBETA rolling window from 252 to 60 days.** — Shortening the beta-neutralization window allows the model to adapt faster to changes in individual security risk profiles, which is crucial for maintaining beta-neutrality during volatile market regimes.
3. **Accelerated DECAYLINEAR windows from 252/120 to 30/90.** — Shorter decay windows reduce the signal lag, allowing the ranking to reflect current market information faster. This addresses the high turnover/low timeliness issue identified in the lineage.

