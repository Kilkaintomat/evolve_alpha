# Factor `3adc06e7` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1103373a`; explore=`5f8416f7`; inspirations=`29172755`, `233d70e0`

## Why this mutation
I am replacing the failed residual momentum and ineffective macro-conditioning with a robust price-volume interplay mechanism. By focusing on volume-weighted price pressure and abnormal volume, I capture transient microstructure anomalies that avoid the decay issues found in the previous iteration.

## Insights used
- The factor utilizes a 60-day momentum signal which is saturated in current literature. Transition towards microstructure-based signals like Corwin-Schultz spread or Amihud liquidity proxies to increase OOD performance.
- The volume-price divergence (CORR(ret, vol)) is a strong signal component. Experiment with abnormal volume measures, such as current_volume / TS_MEAN(volume, 60), to capture transient flow anomalies.

## Concrete changes from the parent
1. **Replaced residual momentum with a VWAP-price divergence signal combined with abnormal volume scaling.** — Residual momentum has proved ineffective (RankIC ~ 0). Price-volume divergence captures conviction-based trends, while abnormal volume isolates liquidity shocks, providing a more persistent edge.
2. **Increased signal decay window to 180 bars and applied post-synthesis normalization.** — Extending the decay window directly addresses the excessive turnover (24.4) observed in the lineage, while post-synthesis normalization maintains cross-sectional integrity, preventing style drift prior to ranking.

