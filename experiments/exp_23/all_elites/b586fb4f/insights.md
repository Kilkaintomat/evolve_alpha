# Factor `b586fb4f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5e1c0d69`; explore=`d147b395`; inspirations=`30496885`, `14332e50`

## Why this mutation
This evolution refines the microstructure-heavy strategy by improving beta-neutralization and signal stability, addressing the poor B2 performance while preserving the beneficial intraday VWAP-deviation mechanism.

## Insights used
- performance_gap - Beta-neutral book (B2) performs poorly (net_pnl -0.22), while long-only performs well (net_pnl 3.56). This implies the factor has market beta bias. Neutralize the factor explicitly using REGBETA.
- turnover_reduction - Factor autocorrelation (0.908) and high signal turnover (61.9) indicate excessive churn. Reduce the sensitivity of DECAYLINEAR or introduce a ranking filter to stabilize the long-only book positions.
- path_quality - Martin recency (-2.63) is low, suggesting inconsistent performance across time. Introduce a volatility-scaling component (e.g., inverse of trailing 20-day standard deviation) to penalize periods of high instability.

## Concrete changes from the parent
1. **Implemented explicit beta-neutralization using a 252-bar REGBETA estimation to eliminate market-sensitive bias.** — The previous factor had strong beta-tracking tendencies that degraded the B2 book returns; subtracting the market-residual component forces the factor to capture idiosyncratic alpha.
2. **Increased DECAYLINEAR window from 20 to 60 bars and incorporated a trailing 20-day volatility scale (inverse TS_STD).** — Expanding the decay window reduces high-frequency churn and lowers turnover costs, while inverse volatility scaling penalizes trades during high-instability regimes to improve Martin recency.

