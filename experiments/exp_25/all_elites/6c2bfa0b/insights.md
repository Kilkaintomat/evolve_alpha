# Factor `6c2bfa0b` — how the LLM arrived at it

**Mutation archetype:** Hybrid Exploration

**Parents:** exploit=`79e71138`; explore=`73af7c4d`; inspirations=`deddb5cc`, `1d320a8d`

## Why this mutation
I am replacing the complex OHLC-based logic with a liquidity-aware microstructure mechanism. By combining Amihud-inspired turnover-to-volatility ratios with a decay-linear smoothing filter, I address both the high-turnover rigidity and the saturation of the previous momentum-style signal.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][beneficial][medium]
- [new_mechanism][neutral][high]

## Concrete changes from the parent
1. **Implemented a microstructure-based signal using volume-to-volatility ratios and decay-linear smoothing.** — Replacing rigid OHLC boolean logic with a continuous liquidity-to-volatility metric captures price pressure effectively. Applying DECAYLINEAR (20-bar) stabilizes the signal, reducing turnover regularizer penalties.
2. **Integrated Amihud-style liquidity proxy using daily turnover and range-based volatility.** — Using high-low ranges (Parkinson-proxies) and turnover creates a robust, non-linear anomaly that diverges from saturated pure momentum styles.

