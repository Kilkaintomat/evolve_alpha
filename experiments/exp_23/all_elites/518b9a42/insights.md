# Factor `518b9a42` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a29ef8a`; explore=`7a0e14d5`; inspirations=`59f63c06`, `ae6c6a0d`

## Why this mutation
This mutation transitions the mechanism from high-turnover intraday price-volume spikes to a structural liquidity-beta interaction model. By using trailing 60-bar windows for liquidity and residualizing returns against the market, we stabilize the factor, reduce turnover churn, and align the signal with idiosyncratic alpha generation as identified in the insights.

## Insights used
- mechanism_design
- turnover_optimization
- performance_gap

## Concrete changes from the parent
1. **Implemented a residualized alpha signal using market-beta neutralization and liquidity-conditioned turnover.** — Residualizing returns via REGBETA removes market-wide noise, while conditioning on relative liquidity ensures the factor targets high-conviction, accessible stocks. This addresses the negative B2_net_pnl and reduces signal noise.
2. **Shifted to longer-horizon decay-based signals using 60-day windows.** — Expanding windows from short-term (4-11 days) to structural (60 days) reduces the signal_turnover_ann and improves RankICIR by focusing on persistent behavioral anomalies rather than transient microstructure noise.

