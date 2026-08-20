# Factor `217c065a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f98c5bd`; explore=`742c3cb6`; inspirations=`79743b89`, `3c7456ef`

## Why this mutation
I am preserving the proven 120-day decay-linear trend momentum while introducing a regime-aware component to address poor Martin recency. By incorporating an overnight gap signal weighted by relative volume, I capture structural information diffusion missed by the previous static trend-reversion blending.

## Insights used
- strategy_mutation [beneficial] [high]: High signal turnover (245) causes a heavy turnover regularizer penalty (0.612). The factor reacts too fast; increasing the EMA window for 'trend' and 'micro_reversion' will lower turnover and improve net fitness.
- mechanism_expansion [beneficial] [low]: The gap_signal relies on simple difference. Incorporate 'overnight volume-to-daytime volume' ratio to weigh the gap; overnight moves on high volume are more predictive of persistence than low-volume gaps.
- threshold_tuning [beneficial] [medium]: The 'micro_reversion' (close/vwap) currently carries a -0.4 weight in raw_signal. Given the 4.0 bar IC decay, the reversion component is likely over-weighted, causing unnecessary churn. Reduce the weight to -0.2.

## Concrete changes from the parent
1. **Increased signal smoothing by extending the decay window for trend momentum and reducing the weight on microstructure reversion.** — Extending the decay window from 80 to 120 days reduces signal churn, while lowering the reversion weight from 0.4 to 0.2 minimizes noise-driven trades, directly targeting the high turnover penalty observed in the lineage.
2. **Enhanced the overnight gap mechanism with a volume-based conviction filter.** — Weighting the overnight gap by the ratio of overnight volume to average daytime volume ensures that the signal reflects high-conviction information diffusion rather than thin-market noise.

