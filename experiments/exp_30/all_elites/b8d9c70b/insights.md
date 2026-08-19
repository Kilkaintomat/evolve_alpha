# Factor `b8d9c70b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a7f41ecb`; explore=`91deef92`; inspirations=`66b503d3`, `fb52ac52`

## Why this mutation
I addressed the high turnover by tightening the signal with a 120-bar decay window and introduced a beta-residualized reversal mechanism to improve skill (RankIC) and beta-neutral book PnL. The new structure replaces simple summation with relative volume-weighted pressure, which effectively penalizes illiquid, high-turnover noise.

## Insights used
- [turnover_reduction]
- [alpha_decoupling]
- [mechanism_shift]

## Concrete changes from the parent
1. **Increased the smoothing decay window from 90 to 120 bars and applied rank-normalization to the liquidity filter.** — Extending the decay window directly addresses the turnover_reg penalty identified in the lineage, while rank-normalization of the liquidity factor ensures that extremely low-volume, noisy stocks do not dominate the alpha signal.
2. **Implemented REGBETA-based residualization on the returns before computing the reversal signal.** — The lineage showed the current signal had poor beta-neutral skill. Residualizing the return component ensures the reversal signal is derived from stock-specific price anomalies rather than common market beta, which directly improves RankICIR.
3. **Weighted the VWAP-Close divergence by relative volume (volume / median volume).** — This mechanism shift captures institutional execution pressure more reliably; high-volume deviations are more meaningful than low-volume noise, reducing false signals and improving the stability of the long-only ranking.

