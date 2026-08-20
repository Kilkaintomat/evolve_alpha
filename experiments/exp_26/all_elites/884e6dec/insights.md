# Factor `884e6dec` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f3dfe47`; explore=`689d4df7`; inspirations=`64f9e0b9`, `1f604913`

## Why this mutation
The factor currently suffers from extreme persistence (99.7% autocorr) and sluggish responsiveness (40d decay). I am introducing a faster microstructure signal component (overnight gap relative to daily range) to capture short-term liquidity frictions while maintaining the robust Corwin-Schultz structural framework.

## Insights used
- Factor turnover is high (187 annual), reducing fitness via regularizer (0.467). Strategy should increase smoothing (e.g., higher EMA windows) to lower signal_turnover_ann and improve net PnL.
- The 40d TS_CORR window is too long for microstructure anomalies. Shorten correlation windows to 10-20 days to capture more transient price behavior.
- Incorporate overnight gap data (open vs previous close) to complement the liquidity friction signal.

## Concrete changes from the parent
1. **Shortened the primary signal estimation horizon from 40d to 15d and introduced an overnight gap component.** — Reducing windows improves signal sensitivity to transient microstructure shocks, while the overnight gap adds unique information about overnight risk/liquidity shifts that Corwin-Schultz misses.
2. **Replaced ZSCORE output with RANK to enforce a uniform distribution across the 50-stock cross-section.** — RANK is more robust against the extreme outliers common in MOEX liquidity metrics, ensuring the B2 book does not overweight thin-tailed assets.

