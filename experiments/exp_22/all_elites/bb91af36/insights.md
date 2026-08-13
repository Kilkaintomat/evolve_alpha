# Factor `bb91af36` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c13bf00c`; explore=`8b47d55f`; inspirations=`87ae893c`, `17174cdf`

## Why this mutation
Increased signal persistence using longer EMA windows on momentum and gap components to reduce excessive turnover. Introduced a non-linear volatility dampener using Parkinson range log-ratios to improve drawdown management during high-volatility regimes.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (103.5) and low autocorrelation (0.844). The current mechanism is too volatile, causing turnover drag. Reduce turnover by increasing EMA windows for components.
- [threshold_tuning][rigid][medium]: The 'scale = 1.0 / (vol_term_struct + 1e-9)' component is intended to dampen high-vol, but the scaling is too aggressive, leading to unstable signal ranking. Replace with a milder log-based dampener.
- [policy_bias][beneficial][medium]: The gap_signal (EMA(gap, 5) * rel_vol) is currently too fast. Given the T+1 execution, decay this signal to favor slower, more persistent overnight momentum.

## Concrete changes from the parent
1. **Increased EMA lookback windows for momentum and gap components; specifically shifted momentum to EMA(60) and gap to EMA(20).** — This reduces signal noise and slows down the ranking turnover, directly addressing the observed high signal turnover and low raw autocorrelation.
2. **Replaced aggressive linear inverse volatility scaling with a logarithmic-based damping mechanism.** — Logarithmic damping prevents rank instability caused by extreme volatility spikes in the denominator, smoothing the factor's response to structural regime shifts.

