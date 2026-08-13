# Factor `9f82eab4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4c251666`; explore=`5d671900`; inspirations=`a5e18336`, `16cc6f46`

## Why this mutation
I am combining the microstructure resilience of the current parent with a new liquidity-alpha interaction principle to address the high-turnover/noise issue. By adding an Amihud-based liquidity filter and replacing the rigid EMA smoothing with adaptive trend-volatility scaling, I expect to improve signal quality.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity gate to prioritize names with stable, noise-free participation; specifically added (ret.abs() / (turnover + 1e-9)).rolling(20).mean() as a noise filter.** — High turnover metrics suggested the signal was capturing noise rather than alpha. Filtering by liquidity quality helps isolate genuine trade-driven price movements.
2. **Replaced rigid EMA smoothing with a volatility-normalized trend measure; specifically scaled the composite signal by an inverse Parkinson-volatility term.** — Rigid smoothing caused lag and missed alpha. Volatility scaling allows the signal to be more aggressive when price movement is conviction-driven and more conservative during high-volatility noise regimes.

