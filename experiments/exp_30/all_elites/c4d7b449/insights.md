# Factor `c4d7b449` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3d70a220`; explore=`dc22626e`; inspirations=`88a25a35`, `55bfd973`

## Why this mutation
I am introducing a dynamic regime-switching mechanism by scaling the momentum component with a trailing Parkinson volatility ratio to filter out noisy regimes, and replacing the rigid EMA smoothing with a more responsive decay mechanism to address the turnover penalty. These structural changes directly target the identified weaknesses in signal stability and market-neutral performance while preserving the core reversal logic.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Introduced a volatility-conditioned signal filter using Parkinson range vol (high/low) to dynamically down-weight reversal signals during high-volatility regimes.** — High volatility often signals microstructure breakdown where simple reversal logic becomes noisy; conditioning alpha on the Parkinson range helps prioritize stable price discovery periods, improving signal quality in volatile market regimes.
2. **Replaced the fixed 20-bar EMA with a shorter, more responsive decay window (12 bars) to reduce lag and improve signal recency.** — High factor turnover and low IC suggested the previous 20-bar window was overly rigid and lagged the fast-moving short-term alpha signals; a 12-bar window balances agility with sufficient smoothing to manage churn.
3. **Added a LEAD-LAG term using the lagged market return to refine beta-neutral predictability.** — The negative B2 net PnL indicated the factor struggled in market-neutral space; incorporating a lead-lag term helps the model anticipate price moves relative to the broader market index, improving idiosyncratic alpha extraction.

