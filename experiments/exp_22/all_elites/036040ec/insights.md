# Factor `036040ec` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`96e27158`; explore=`41b3d73e`; inspirations=`9829fa2b`, `c1e1f625`

## Why this mutation
The factor currently suffers from high turnover and inconsistent recent performance (negative martin_recency). By shifting to a slower, more stable decay and incorporating a regime-sensitive macro tilt, we aim to capture persistent structural signals while reducing transaction cost drag.

## Insights used
- [strategy_innovation][beneficial][high]
- [parameter_tuning][fragile][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Increased the final smoothing window from 10 to 40 days to reduce signal turnover and improve the turnover regularizer component of fitness.** — High turnover (due to the previous 10-bar EMA) was eroding the book's net PnL; longer smoothing stabilizes the rank, favoring signal persistence over high-frequency noise.
2. **Introduced a regime-dependent indicator by multiplying the raw signal by the sign of the 20-day USDRUB change.** — MOEX assets are highly sensitive to FX shifts; conditioning the factor on the prevailing currency trend helps align the signal with macro-risk regimes, potentially stabilizing performance.

