# Factor `917b85c8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c9245bc9`; explore=`9678f328`; inspirations=`09d8d118`, `068e918b`

## Why this mutation
The current signal suffers from high turnover and inconsistent performance (Martin Recency). I am introducing a dual-horizon momentum structure to improve decay stability and replacing the churn-prone 12-bar EMA with a more robust, volatility-scaled decay mechanism to improve signal persistence and reduce turnover.

## Insights used
- [turnover_optimization]
- [alpha_decay_adjustment]
- [mechanism_design]

## Concrete changes from the parent
1. **Implemented a dual-horizon trend mechanism combining a medium-term (45d) and long-term (126d) decay trend.** — Blending signals at different horizons reduces the information decay rate and creates a more persistent signal, helping to mitigate the rapid IC decay observed in short-term structures.
2. **Replaced simple EMA smoothing with a volatility-weighted DECAYLINEAR process.** — Volatility-weighting ensures that the signal becomes less sensitive during high-noise regimes, which directly improves risk-adjusted returns and stabilizes the signal ranking.
3. **Increased the liquidity gate window from 2 to 10 days.** — Noise in the Corwin-Schultz spread proxy is smoothed over a longer interval, preventing spurious signal spikes that contribute to high turnover without real alpha.

