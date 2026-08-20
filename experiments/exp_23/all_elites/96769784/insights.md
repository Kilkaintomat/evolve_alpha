# Factor `96769784` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ceae14c8`; explore=`0c594d75`; inspirations=`d887e8f7`, `c962b132`

## Why this mutation
I am preserving the successful macro-beta sensitivity mechanism while improving signal stability and reducing wasteful turnover by using a more adaptive liquidity proxy and a more robust volatility measure. By switching from a simple 21-day standard deviation to a range-based Parkinson volatility and adopting a 60-day relative turnover, the factor becomes less sensitive to short-term micro-noise and better aligned with the 60-day liquidity mandate.

## Insights used
- [policy_bias_optimization][beneficial][medium]
- [threshold_tuning][fragile][high]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced short-term standard deviation with Parkinson range-based volatility to improve robustness against transient volatility spikes.** — Parkinson volatility (using High/Low range) is more efficient than standard-deviation based volatility for capturing extreme price action, leading to more stable signals during regimes of high volatility.
2. **Updated liquidity ranking from 21-day average to 60-day relative turnover.** — Aligning the liquidity proxy with the 60-day window used for universe membership ensures the signal remains relevant for liquid stocks, reducing erratic ranking behavior in stocks that may have drifted out of the target liquidity profile.
3. **Increased reliance on the USDRUB macro-beta component by boosting its relative weight.** — Since USDRUB beta showed lower style correlation, increasing its weight allows the model to capture more idiosyncratic alpha that is not merely reflecting broad market momentum.

