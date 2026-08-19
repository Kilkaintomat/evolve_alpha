# Factor `62137944` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9f51479c`; explore=`66b503d3`; inspirations=`083fe757`, `91deef92`

## Why this mutation
Increased the smoothing decay window to stabilize the ranking and reduce signal churn as suggested by turnover optimization insights. Introduced regime-switching modulation using USDRUB volatility trends to address the poor Martin recency scores.

## Insights used
- [turnover_optimization]
- [performance_analysis]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 180 bars.** — High annual turnover was significantly penalizing fitness; a longer smoothing window stabilizes the signal and reduces costly churn.
2. **Introduced a regime-switching multiplier based on the 20-bar trend of USDRUB.** — Incorporating macro-sensitivity (USDRUB trend) as a signal bias helps adapt to different market regimes, aiming to improve the consistency of returns across time blocks (Martin recency).

