# Factor `d30d3a36` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`05455850`; explore=`cb7fde20`; inspirations=`8cd9bb86`, `69548b5d`

## Why this mutation
The previous mechanism suffered from signal dilution due to macro-trend multipliers and sluggish decay. This iteration replaces the macro-trend with a liquidity-conditioned reversal mechanism and uses robust rank-based normalization to improve cross-sectional stability and capture microstructure frictions, correcting for the poor RankIC observed in the lineage.

## Insights used
- [mechanism_design][beneficial][high]: Introduce a liquidity-conditioned reversal mechanism. Replace the weak momentum term with a short-term (1-5 day) return reversal adjusted by the Amihud illiquidity proxy to capture microstructure frictions.
- [strategy_mutation][beneficial][medium]: The turnover-ratio adjustment momentum / turnover is highly unstable. Replace this with a robust rank-based normalization to prevent outliers in illiquid names from inflating the factor variance.
- [parameter_tuning][fragile][medium]: The decay window (60) is too long for the observed RankIC decay (2.5 bars). The signal is likely too sluggish to capture market alpha, causing the high turnover (17.6) and poor ICIR.

## Concrete changes from the parent
1. **Implemented a short-term (3-day) return reversal signal conditioned by the Amihud liquidity proxy (abs(ret)/value).** — This targets microstructure mean-reversion anomalies more directly than the previous broad momentum signal, which reduces noise and improves information overlap with the observed decay horizon.
2. **Replaced arithmetic scaling with rank-based normalization (RANK) for all intermediate signal components.** — Rank-based scaling is significantly more robust to the extreme outliers and volatility spikes in illiquid stocks that previously destabilized the factor and caused poor RankIC consistency.
3. **Reduced the smoothing decay window from 60 to 10 bars.** — Matching the signal decay to the 2.5-bar observed horizon prevents significant lag in signal delivery, which directly addresses the excessive turnover and sluggishness identified in the lineage.

