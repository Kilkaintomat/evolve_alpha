# Factor `07eb98bd` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9377f032`; explore=`c79326ef`; inspirations=`e0bb385b`, `4226df26`

## Why this mutation
The model was hampered by extreme signal rigidity (autocorr 0.974) and poor risk-adjusted returns. I am replacing the static EMA mechanism with a dynamic volatility-capped signal that combines overnight gap behavior and Corwin-Schultz liquidity frictions to improve agility and reduce the drawdown profile.

## Insights used
- [strategy_mutation][harmful][high]: Factor is too slow (autocorr 0.974). EMA(30) is effectively locking the signal state. Reduce EMA window to 5-10 to increase agility and reduce decay horizon.
- [strategy_mutation][beneficial][medium]: Volatility scaling (Parkinson 20-day) is too generic. Use Corwin-Schultz spread estimator to better capture liquidity-based microstructure frictions instead of pure range.
- [strategy_mutation][beneficial][high]: Incorporate intraday gap behavior (open-to-close vs close-to-open) as a separate signal component to distinguish overnight risk from intraday momentum.

## Concrete changes from the parent
1. **Replaced the slow EMA smoothing with a fast, volatility-adjusted signal construction.** — High rank autocorrelation indicates the signal is stale. By switching to a 10-bar EMA and scaling by a refined liquidity-based volatility measure (Corwin-Schultz), we increase signal responsiveness to current market conditions.
2. **Introduced intraday gap and overnight return components.** — Overnight price action often contains distinct microstructure information not present in intra-day momentum; separating these allows for a cleaner signal core.

