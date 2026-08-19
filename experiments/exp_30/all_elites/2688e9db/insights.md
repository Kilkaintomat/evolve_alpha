# Factor `2688e9db` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`3439c8da`; inspirations=`88afc093`, `57160801`

## Why this mutation
The current microstructure-based signal suffers from high turnover and noise. I have introduced a volume-weighted liquidity pressure mechanism scaled by Parkinson volatility to prioritize high-conviction signals while enforcing significantly lower turnover via a slower 60-bar decay.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][neutral][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced simple VWAP divergence with a volume-weighted spread proxy.** — Normalizing the signal by daily turnover (volume / shares) filters out noise-driven microstructure events, focusing on high-conviction liquidity pressure that is more likely to persist.
2. **Scaled the signal by a 20-bar rolling Parkinson volatility (high/low range).** — Scaling by intraday volatility acts as a natural noise-suppressor, ensuring the factor doesn't over-react to low-volatility, low-information bars.
3. **Switched from 20-bar EMA to a 60-bar DECAYLINEAR filter.** — A longer-term linear decay is less reactive than exponential smoothing, effectively reducing signal turnover and lowering the turnover regularizer penalty.

