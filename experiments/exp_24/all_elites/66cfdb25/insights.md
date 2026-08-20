# Factor `66cfdb25` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e2237077`; explore=`5468d356`; inspirations=`aea206d9`, `7fdc3f72`

## Why this mutation
The current factor suffers from high turnover and near-zero signal persistence (ic_decay_horizon=1.0). I am addressing this by shortening the estimation windows (from 252 to 60/20) to better match the information decay, introducing a lead-lag microstructure component (Overnight-Intraday correlation), and replacing the slow EMA with a more responsive DECAYLINEAR to improve fitness.

## Insights used
- [signal_decay][harmful][high]
- [mechanism_expansion][beneficial][high]
- [parameter_optimization][rigid][medium]

## Concrete changes from the parent
1. **Shortened estimation windows for trend consistency and liquidity proxies from 60/252 to 20/60 days.** — The information decay horizon is very short (1 day), suggesting that 252-day windows are too slow to capture alpha; shortening them improves the signal-to-noise ratio for short-term persistence.
2. **Integrated an overnight-intraday correlation component into the raw signal.** — Microstructure signals often exhibit reversals between the overnight gap and the subsequent intraday return; adding this interaction captures structural price behavior not present in the original design.
3. **Replaced the 252-day EMA with a 90-day DECAYLINEAR smoothing mechanism.** — A 252-day EMA is too slow for the current signal dynamics; DECAYLINEAR provides persistence while remaining responsive to newer information, helping reduce turnover cost significantly.

