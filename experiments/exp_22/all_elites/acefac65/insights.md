# Factor `acefac65` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`900f0de6`; explore=`b971297d`; inspirations=`2637fe20`, `76c21ba3`

## Why this mutation
I targeted the high signal turnover and poor RankIC of the current program by smoothing the raw signal with a 40-day EMA and introducing a liquidity-conditioned multiplier. These changes address the turnover regularizer penalty while improving the information horizon and signal stability.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Applied a 40-day EMA smoothing to the composite signal.** — High signal turnover (243.5) severely penalizes fitness. EMA smoothing reduces churn, improves stationarity, and lowers the turnover regularizer penalty as seen in high-performing lineage.
2. **Integrated an abnormal turnover multiplier, capping the signal based on current vs trailing 20-day average turnover.** — Liquidity-based weighting filters out noise-driven entries and ensures signal strength correlates with trading interest, capturing short-term accumulation cycles.
3. **Shortened beta estimation period for residualization to 20 days and applied a sign-preserving non-linear transformation to the gap signal.** — A 20-day beta provides a more responsive idiosyncratic capture than the previous static 60-day window, helping adapt to shifting market regimes.

