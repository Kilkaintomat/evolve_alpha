# Factor `bb90279e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2ac23c54`; explore=`958ea781`; inspirations=`62137944`, `0a53e439`

## Why this mutation
I am introducing a multi-day volume-price microstructure signal (VWAP divergence) combined with a robust overnight gap feature to replace the noisy Amihud-macro factor. This hybrid approach leverages structural market habits while utilizing a smoothing mechanism to address the turnover penalty and low decay horizon identified in the lineage.

## Insights used
- Signal turnover is excessive (591.9), driving a massive penalty. The 60-bar EMA reversion is too volatile. Replace EMA with a DECAYLINEAR or increase the lookback period to stabilize the ranking.
- Incorporate an overnight gap feature (open/close ratio) to exploit the daily structural liquidity pattern distinct from the 250-bar residual momentum.
- Incorporate volume-price interplay, such as VWAP-Close divergence, to capture microstructure-driven price discovery.

## Concrete changes from the parent
1. **Replaced the brittle Amihud macro-conditioned factor with a composite of VWAP-price divergence and overnight gap reversal.** — Microstructure-driven anomalies like VWAP divergence are more persistent and less prone to the high-churn macro-trend reversals observed in the current lineage, helping improve the information decay profile.
2. **Introduced DECAYLINEAR smoothing (120 bars) on the final signal combination.** — Signal turnover was identified as a primary cause of low fitness; applying a long-memory linear decay filter enforces persistence and significantly reduces the annual gross turnover penalty.

