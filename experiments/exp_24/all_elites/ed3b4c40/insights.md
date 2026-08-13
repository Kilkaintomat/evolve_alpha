# Factor `ed3b4c40` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c99b1f0`; explore=`bc100e6b`; inspirations=`956b1c33`, `676d3ac0`

## Why this mutation
The parent program suffers from high turnover and negative beta-neutral alpha. By integrating a beta-residual correction and switching from raw price levels to stationary daily returns, we isolate alpha and reduce sensitivity to structural drift, while retaining the proven Parkinson volatility dampener.

## Insights used
- [strategy_mutation][beneficial][high]: The negative b2_net_pnl suggests the factor performs poorly in market-neutral settings. Introduce a beta-residual correction using REGBETA(c, mkt_ret, 252) to isolate alpha from index exposure.
- [strategy_mutation][fragile][high]: The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.

## Concrete changes from the parent
1. **Implemented beta-residual alpha correction using 252-day REGBETA on daily returns.** — Neutralizing index beta helps improve the B2 (beta-neutral) performance, ensuring the ranking captures stock-specific skill rather than market exposure.
2. **Shifted all signal primitives from raw level-based formulas to daily returns (ret).** — Raw price levels contain structural/inflationary drift. Using returns ensures stationary inputs, which improves the robustness of the cross-sectional ranking across regimes.

