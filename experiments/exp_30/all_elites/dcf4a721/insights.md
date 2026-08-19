# Factor `dcf4a721` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`891fe145`; explore=`91deef92`; inspirations=`66b503d3`, `a7f41ecb`

## Why this mutation
To break the style-correlation trap and improve beta-neutral performance, I replaced the generic mean-reversion signal with an Amihud-weighted microstructure pressure mechanism. This approach explicitly addresses the lack of beta-neutral skill by incorporating beta-residualization and liquidity-adjusted volume weightings.

## Insights used
- alpha_decoupling
- mechanism_shift
- feature_engineering

## Concrete changes from the parent
1. **Implemented explicit beta-residualization using REGBETA against market returns and integrated an Amihud-style liquidity multiplier.** — Residualization removes market-driven noise, isolating alpha, while the Amihud multiplier (abs(ret)/value) suppresses signals from illiquid, high-transaction-cost names, directly addressing the poor B2 net_pnl.
2. **Replaced the simple linear sum of returns with a volume-weighted VWAP-close divergence and increased the smoothing window.** — Weighting the microstructure divergence by relative volume (volume/median volume) captures genuine institutional execution pressure, and increasing smoothing reduces churn to optimize the turnover-penalty balance.

