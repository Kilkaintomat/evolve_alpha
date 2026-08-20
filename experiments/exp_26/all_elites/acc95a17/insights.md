# Factor `acc95a17` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5246652a`; explore=`2d91b5c2`; inspirations=`41af55b2`, `124498e7`

## Why this mutation
We prioritize reducing signal turnover by shortening the smoothing EMA and refining the weighting scheme, while simultaneously introducing a macro-regime gate using USDRUB/brent trends to improve the Martin_recency metric. This balances responsiveness with structural stability.

## Insights used
- High factor_autocorr_raw (0.977) and signal_turnover_ann (39.1) indicate excessive smoothing. The 20-day EMA and 60-day DECAYLINEAR windows are too long, causing signal lag. Reduce EMA window to 5-10 days to improve recency.
- The Martin_recency (-2.924) is poor, suggesting the factor performance is unstable across time regimes. Introduce a regime-switching mechanism using USDRUB or brent trends to gate the signal interaction, rather than static weights.

## Concrete changes from the parent
1. **Shortened the signal smoothing EMA window and introduced a macro-regime gating mechanism.** — Reducing the EMA from 20 to 8 days improves signal recency and reduces lag, while the macro-gate (based on FX/Commodity volatility) allows the factor to dampen exposure during unstable market regimes, addressing the poor Martin ratio.

