# Factor `18fccc8f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cb81f7a3`; explore=`39ca3e48`; inspirations=`72be62d8`, `a1b6756c`

## Why this mutation
I am addressing the high turnover and decay issues identified in current lineage by lengthening the smoothing horizon and introducing a volatility-adjusted scaling factor. By shifting from a simple 15-day linear decay to a 60-day window and applying inverse-volatility scaling, I intend to stabilize the signal and improve the recency-weighted Martin ratio.

## Insights used
- [model_decay][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Extended the smoothing horizon and incorporated inverse-volatility scaling.** — Increasing the DECAYLINEAR window from 15 to 60 bars reduces signal noise and turnover, while multiplying by 1/TS_STD(ret, 20) penalizes high-variance assets, improving risk-adjusted performance.
2. **Incorporated a market-neutralizing term using REGBETA.** — Introducing a market-neutrality filter via REGBETA against the market return helps remove drift and improves the ranking's relative value signal.

