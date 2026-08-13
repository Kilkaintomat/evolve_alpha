# Factor `8cc6ed93` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`c09ca2de`; explore=`bb91af36`; inspirations=`cd03cd5d`, `e4ffca24`

## Why this mutation
The factor currently suffers from high style correlation and excessive turnover, typical of momentum clones. I am stabilizing the signal by replacing the static trend calculation with a volume-weighted residual momentum normalized by a volatility term structure, and dampening regime shifts using a macro-conditioning signal derived from USDRUB trends.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Replaced the static 60-day trend with a volatility-normalized, volume-weighted residual return.** — This increases signal persistence and reduces noise by weighting momentum by conviction (volume) and scaling by asset-specific volatility, which mimics the structure of high-performing factors in the archive.
2. **Implemented a macro-conditioning multiplier using the SIGN of the 20-day USDRUB return.** — Incorporating the FX trend provides a regime-switching mechanism that aligns the factor with broader market risk appetite, helping to reduce drawdowns and improve the Martin ratio.

