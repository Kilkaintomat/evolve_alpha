# Factor `a4b5f458` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ff1b2fa1`; explore=`78d5b328`; inspirations=`fcc75cf5`, `4a47e48d`

## Why this mutation
This mutation improves the Alpha#8 mechanism by integrating institutional turnover-driven signal persistence and macro-regime filtering to enhance recency-weighted consistency. By replacing the simple shift with an EWMA-smoothed volume-price interaction and adding a USDRUB-based regime filter, the mechanism gains robustness and reduces turnover-related penalties while maintaining its low style correlation.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Integrated volume-conditioned price momentum to capture institutional flow pressure.** — Multiplying the momentum signal by turnover volume filters out idiosyncratic noise, focusing the alpha on periods of higher institutional activity, which typically improves signal reliability.
2. **Replaced static shift-based lags with EWMA-based decay smoothing for improved signal persistence.** — Replacing discrete lag shifts with EWMA reduces sensitivity to daily micro-noise, effectively lowering the turnover regularizer penalty by creating more stable factor values over time.
3. **Added a macro-regime filter using the sign of the USDRUB 20-day return.** — Incorporating USDRUB sensitivity accounts for the ruble-linked macro risk environment, improving the factor's performance consistency across different currency regimes and potentially increasing Martin recency.

