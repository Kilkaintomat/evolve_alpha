# Factor `8033ffb5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1e4226eb`; explore=`25e417e8`; inspirations=`3e66429d`, `79e71138`

## Why this mutation
I am introducing a multi-horizon liquidity-to-volatility ratio combined with a regime-aware trend to break the high-autocorrelation plateau. By replacing the rigid 60-day EMA with a dynamic dual-lookback mechanism, we reduce signal staleness while keeping turnover low.

## Insights used
- turnover_optimization
- rigid_parameter
- signal_correlation

## Concrete changes from the parent
1. **Implemented a dual-lookback mechanism for microstructure shocks using 20 and 120-bar rolling windows to capture both short-term momentum and long-term liquidity regimes.** — Moving away from hardcoded 60-bar windows allows the factor to adapt to different information decay rates, addressing the rigidity found in the parent model.
2. **Added a short-term reversal component (-1 * RET(5)) normalized by volatility to improve RankIC and reduce signal crowding.** — Integrating a short-term reversal signal counteracts the high rank autocorrelation (0.989) and improves the factor's sensitivity to transient microstructure anomalies.

