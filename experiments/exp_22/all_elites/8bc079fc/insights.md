# Factor `8bc079fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d15f5b7f`; explore=`a01281c7`; inspirations=`704d4035`, `f2e7b58b`

## Why this mutation
I introduced a beta-residualized alpha mechanism, explicitly removing market exposure, and replaced the raw standard deviation with a Parkinson range volatility proxy to better capture intraday liquidity/risk dynamics. These changes address the need for robust beta-neutralization and improved volatility-weighted signal scaling, aiming for higher RankICIR and consistency.

## Insights used
- signal_neutralization
- volatility_scaling
- turnover_reduction

## Concrete changes from the parent
1. **Implemented REGBETA-based residualization to produce a beta-neutral alpha.** — Explicitly neutralizing the factor against the IMOEX market return ensures that the ranking captures asset-specific performance rather than market-driven beta, improving the robustness of the RankIC against the beta-residual forward return.
2. **Replaced TS_STD volatility scaling with a Parkinson range volatility proxy (log(H/L)^2).** — Parkinson volatility captures intraday price range variations more effectively than trailing standard deviation of returns, providing a more stable volatility-adjustment mechanism that better reflects intraday information risk.
3. **Reduced smoothing window (DECAYLINEAR) from 10 to 5 bars.** — By shortening the smoothing window, the factor becomes more responsive to recent information, which directly counters the high signal turnover and lag in responsiveness, helping to improve RankICIR.

