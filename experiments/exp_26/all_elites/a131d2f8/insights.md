# Factor `a131d2f8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b35abf8d`; explore=`0556b894`; inspirations=`5c7cab1c`, `fa7605a7`

## Why this mutation
I am combining the liquidity-sensitive microstructure information (turnover-based) with a volatility-adjusted momentum signal to address the low turnover efficiency and poor martin_recency. This balances the momentum-style signal from the first parent with the microstructure exploration suggested by the second, creating a more robust, faster-reacting factor.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.944) indicates an extremely slow, low-churn signal. Introduce a faster-moving component or a mean-reverting term to improve RankICIR and reduce turnover costs.
- [mechanism_expansion][beneficial][high]: The current mechanism is a simple recency-of-high. Combine this with the Amihud liquidity measure or Corwin-Schultz spread to incorporate microstructure frictions, which are currently underexplored for this library.
- [strategy_mutation][beneficial][medium]: Add a volatility-adjusted component by dividing the IMAX signal by a rolling standard deviation (e.g., TS_STD(ret, 60)) to penalize high-volatility lottery stocks.

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity proxy into the momentum factor by dividing price improvement by volume turnover; specifically, using (close / SHIFT(close, 1)) / (turnover + 1e-9).** — Microstructure frictions are a rich, underutilized source of alpha. Normalizing price moves by turnover helps identify stocks where price changes are more significant relative to trading volume, filtering out noise in low-liquidity names.
2. **Replaced the baseline slow-moving IMAX recency signal with a volatility-adjusted momentum term: (TS_MEAN(ret, 20) / TS_STD(ret, 20)).** — This reduces signal inertia and penalizes high-volatility lottery stocks, directly addressing the poor martin_recency and long decay horizon of the parent.

