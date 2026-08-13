# Factor `40e0de34` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c0e53e`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `342929e0`

## Why this mutation
I introduced a dynamic liquidity-beta interaction to replace the crowded residual momentum component, effectively diversifying the mechanism and reducing style correlation. By replacing the static EMA with a turnover-relative spread measure and adding dynamic thresholding for the liquidity gate, the factor becomes more adaptive to market regime changes.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the static residual momentum signal with a dynamic liquidity-beta interaction; specifically, replaced the 60-day momentum with the product of residual return and the rolling beta to market liquidity.** — This reduces reliance on the crowded momentum style and improves alignment with idiosyncratic microstructure shocks, making the signal more unique and robust.
2. **Replaced the fixed EMA smoothing with a turnover-relative microstructure friction measure; specifically, replaced the spread proxy with the ratio of the Corwin-Schultz spread to daily turnover.** — Microstructure frictions are more accurately captured when scaled by trade volume, as it distinguishes between genuine high-cost illiquidity and temporary price noise.
3. **Implemented dynamic thresholding for the liquidity sigmoid gate; specifically, the threshold is now set by the 252-day trailing percentile of the relative Amihud ratio.** — A static gate is brittle in dynamic markets; dynamic thresholds allow the factor to adapt its liquidity filter to market-wide volatility regimes, reducing signal noise during liquidity storms.

