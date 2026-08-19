# Factor `a9afc4a3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`0ab675f1`; inspirations=`82579af3`, `0e908435`

## Why this mutation
The original benchmark-dependent logic suffers from excessive turnover and rigid 50-bar windows. By replacing it with an overnight-intraday decomposition (gap-to-day ratio) and applying a longer-horizon EMA smoothing, we preserve the signal's information while significantly lowering turnover-induced penalties and improving RankIC stability.

## Insights used
- [turnover_reduction]
- [signal_decomposition]
- [parameter_tuning]

## Concrete changes from the parent
1. **Decomposed the price return into overnight gap and intraday components to capture distinct alpha sources.** — Overnight price moves often contain different information than intraday moves; utilizing the gap-to-day ratio provides a more structured signal than simple close/open counts.
2. **Replaced the rigid 50-bar count with a decayed EMA-smoothed ratio of price performance.** — EMA smoothing reduces signal churn (improving turnover metrics) while allowing the signal to adapt to recent regimes without being bound by fixed windows.

