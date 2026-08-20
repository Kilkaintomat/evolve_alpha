# Factor `2bd45786` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`88a25a35`; explore=`b3a86318`; inspirations=`3d70a220`, `ae5329f3`

## Why this mutation
The existing strategy relies on excessive smoothing and redundant Parkinson-volatility scaling, leading to high style correlation and low information decay. I am replacing the rigid, low-RankIC signal with a liquidity-conditioned reversal mechanism using Amihud-style volume-weighted price pressure, shifting focus to price-volume interplay to improve library diversity and alpha robustness.

## Insights used
- [strategy_mutation][beneficial][medium]
- [mechanism_expansion][beneficial][high]
- [signal_decomposition][beneficial][high]

## Concrete changes from the parent
1. **Replaced the slow, Parkinson-volatility-normalized price-level signal with a liquidity-conditioned reversal signal based on intraday price-volume pressure.** — The previous signal was style-clustered and had near-zero RankIC. By conditioning the reversal on daily turnover (Amihud-style), we prioritize signals where price moves lack volume support, which is a known source of microstructure-based alpha.
2. **Incorporated overnight/intraday return decomposition into the liquidity-weighted reversal.** — Overnight gaps and intraday pressure behave differently regarding mean reversion. By decomposing the return, we capture distinct microstructure anomalies that were previously ignored by the simple TS_MIN signal.

