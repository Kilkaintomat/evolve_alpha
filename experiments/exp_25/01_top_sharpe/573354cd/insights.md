# Factor `573354cd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0bd4c3e5`; explore=`0546b62d`; inspirations=`b35d0c0c`, `37d047de`

## Why this mutation
I am merging the structural robustness of additive rank signals with a multiplicative abnormal volume filter to improve the signal-to-noise ratio. By aligning the decay windows with the observed information horizon, I aim to reduce unnecessary turnover while maintaining momentum-reversal effectiveness.

## Insights used
- Factor displays high autocorrelation (0.924) and high turnover (69.8), suggesting redundant churn. Current mechanism blends two signals (gap, vwap) additively; shift to multiplicative or conditional logic to improve ICIR.
- Current price-volume signal (VWAP divergence) is basic. Introduce an abnormal volume component (e.g., volume/TS_MEAN(volume, 60)) to filter divergence, improving the signal-to-noise ratio.

## Concrete changes from the parent
1. **Implemented a multiplicative abnormal volume filter for the VWAP divergence signal.** — By scaling the micro-friction signal by relative trading activity, the alpha focuses on high-conviction institutional moves rather than transient low-volume noise, reducing signal churn.
2. **Aligned decay horizons to the 35-day observed IC decay horizon.** — Shortening the decay from 60 days to a more adaptive window improves the signal's responsiveness to recent microstructure shifts, helping to stabilize the Martin ratio.

