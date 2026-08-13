# Factor `f37bc735` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`94d2da63`; explore=`63459cad`; inspirations=`cf3d1828`, `0150167a`

## Why this mutation
Increased the DECAYLINEAR smoothing window to 60 days to address high turnover, and implemented a turnover-based liquidity dampener to mitigate execution slippage. This preserves the proven VWAP-divergence mechanism while addressing the identified turnover and consistency weaknesses.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (197.3) is excessive, severely penalizing fitness. Increase DECAYLINEAR window from 20 to 60-120 to reduce churn and target higher rank autocorrelation (currently 0.426, target > 0.8).
- [strategy_mutation][beneficial][high]: Turnover costs are destroying net PnL. Integrate a liquidity dampener (e.g., Amihud or turnover ratio) to shrink factor weights for names with low trading activity, reducing execution slippage.

## Concrete changes from the parent
1. **Increased signal smoothing window and applied a liquidity-based weight dampener.** — Increasing the DECAYLINEAR window directly targets the high signal turnover identified in the lineage, while the turnover-ratio liquidity dampener improves execution quality by reducing exposure to illiquid names that suffer from higher slippage in a long-only book.

