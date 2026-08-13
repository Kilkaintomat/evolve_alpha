# Factor `7294bcd4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7e8ae30a`; explore=`34c90344`; inspirations=`7103582c`, `96e21cea`

## Why this mutation
The new mechanism combines intraday microstructure (VWAP-close divergence) with established idiosyncratic momentum (residual returns) to capture alpha beyond standard style correlates. By replacing rigid windowing with an adaptive dual-scale decay and normalizing for volatility, we stabilize the signal and address the high-turnover/consistency issues highlighted in lineage.

## Insights used
- strategy_mutation
- mechanism_design
- liquidity_logic

## Concrete changes from the parent
1. **Implemented a dual-scale VWAP-close divergence signal normalized by rolling volatility.** — VWAP-close divergence captures intraday liquidity pressure. Normalizing by Parkinson range volatility ensures the signal reacts to structural volatility changes rather than just price level, improving stability across regimes.
2. **Replaced fixed decay windows with a combined multi-scale DECAYLINEAR smoothing.** — Combining 20 and 60-day decay windows allows the factor to capture both fast-moving microstructure alpha and slower-moving trend information, reducing the risk of stale signals while keeping turnover manageable.

