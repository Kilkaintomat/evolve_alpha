# Factor `f34ac6b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c01f37c0`; explore=`584d3ae3`; inspirations=`72be62d8`, `3033a7e3`

## Why this mutation
The signal lacked information horizon (decay=1.0) and suffered from noisy macro-regime gates. I replaced the aggressive 126-bar EMA with a balanced 20-bar EMA to capture faster alpha and integrated an overnight gap component and Amihud-style liquidity risk to improve signal conviction and reduce noise.

## Insights used
- [strategy_mutation][harmful][high]: The signal has extremely low information horizon (ic_decay_horizon_raw=1.0). The 126-bar EMA smoothing is too aggressive, masking short-term alpha alpha signals. Reduce EMA window to 5-10 bars to capture faster alpha.
- [strategy_mutation][beneficial][medium]: The liquidity-gate (t / TS_MEAN(t, 60)) is beneficial for coverage but doesn't capture microstructure risk. Introduce an Amihud liquidity proxy (abs(ret) / value) to better penalize illiquid, high-slippage names.
- [mechanism_expansion][beneficial][high]: Introduce an overnight component: (open/prev_close - 1). The current model only uses intraday/close-vwap stats; combining the overnight gap with intraday pressure often decorrelates the signal from pure momentum.

## Concrete changes from the parent
1. **Reduced smoothing window to 20 bars and integrated overnight component.** — Replacing the 126-bar EMA with a 20-bar EMA captures higher-frequency alpha, while the overnight gap (open/prev_close - 1) adds a decorrelated source of return, widening the signal breadth beyond intraday price pressure.
2. **Replaced simple volume liquidity gating with Amihud illiquidity proxy.** — Using abs(ret)/value as a proxy for Amihud liquidity better reflects the actual friction of trading, allowing the factor to naturally penalize illiquid stocks that generate high noise, improving the rank_icir.

