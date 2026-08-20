# Factor `4c9fdc3f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`055f7b59`; explore=`c95ea8a4`; inspirations=`6fbba67a`, `2be643c1`

## Why this mutation
I am introducing a lead-lag mechanism that captures market-wide friction effects, addressing the negative PnL in beta-neutral strategies by better aligning idiosyncratic alpha. The code integrates volatility-scaling using inverse TS_STD as a safety gate to dampen entries during extreme volatility, protecting against the low Martin ratio observed in the lineage.

## Insights used
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Incorporated a cross-sectional lead-lag signal by correlating stock returns with lagged market returns.** — This captures market-wide friction effects distinct from the current liquidity/macro proxy, potentially stabilizing idiosyncratic alpha performance.
2. **Added volatility scaling by applying inverse TS_STD to the raw alpha.** — This dampens entries during extreme volatility spikes, addressing the observed low Martin ratio and protecting the strategy from high drawdown regimes.
3. **Replaced pure RANKing with a non-linear sigmoid-style transformation before ranking.** — This reduces the weight of extreme outliers in the liquidity-impact calculation, stabilizing the signal distribution and improving robustness.

