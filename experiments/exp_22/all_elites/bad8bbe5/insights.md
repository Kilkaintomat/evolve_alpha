# Factor `bad8bbe5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17174cdf`; explore=`8b47d55f`; inspirations=`87ae893c`, `a0ac818c`

## Why this mutation
I am introducing a macro-conditional trigger and replacing the aggressive inverse volatility scaling with a non-linear log-based dampener to address the instability identified in the lineage. By combining a new Parkinson-based structural volatility regime factor with a decayed overnight gap component, I expect to improve signal persistence and reduce the turnover drag.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][rigid][medium]
- [mechanism_design][beneficial][medium]
- [policy_bias][beneficial][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced simple inverse volatility scaling with a log-based dampener on the Parkinson volatility ratio.** — Linear inverse scaling was too aggressive during high-volatility spikes, causing signal instability. The log transform provides a smoother, more resilient damping effect during regime shifts.
2. **Integrated a macro-conditional USDRUB price trend to act as a regime trigger.** — Poor Martin recency scores suggest the alpha is regime-dependent. Conditioning on macro trends helps identify market environments where the strategy is less likely to perform.
3. **Increased EMA lookback windows for the overnight gap signal.** — Short-window gap signals are inherently noisy and contribute to excessive turnover. Decaying the gap signal with a longer lookback favors persistent overnight momentum over transient gaps.

