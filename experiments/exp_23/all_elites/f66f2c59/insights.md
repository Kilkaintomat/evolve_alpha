# Factor `f66f2c59` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38f1218d`; explore=`bb5231d1`; inspirations=`5a782c31`, `d6cda5f1`

## Why this mutation
This mutation improves turnover stability by replacing short-term volatile signals with a smoothed multi-factor momentum and liquidity core. By introducing a decay-controlled microstructure sensitivity and a smoothed Parkinson volatility gate, the configuration aims to better balance short-term reactive alpha with the long-term persistence required by a long-only book.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a smoothed momentum core using a weighted blend of short and medium-term decay windows.** — Combining different decay horizons (20 and 40 days) provides both responsiveness and stability, preventing the signal from being dominated by transient noise and improving ICIR consistency.
2. **Replaced simple volatility scaling with a smoothed Parkinson range regime gate.** — Smoothing the volatility proxy reduces signal churn during market turbulence, preventing the rank signal from resetting abruptly when market volatility spikes.
3. **Added a liquidity-aware Amihud shock gate to discount illiquid assets.** — Discounting illiquid assets suppresses noisy, high-impact signals that would otherwise incur high slippage costs, effectively optimizing the net turnover penalty.

