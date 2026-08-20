# Factor `a872e1c4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0add1636`; explore=`cd606ac9`; inspirations=`80a912da`, `8e2ae1c8`

## Why this mutation
I am shifting the alpha focus from long-term momentum to microstructure-based intraday signals by replacing the static smoothing with a more responsive decay and adding a volume-weighted gap interaction. This addresses the excessive signal autocorrelation (0.983) and inconsistent performance (martin_recency) observed in the parent while diversifying the signal source.

## Insights used
- High factor_autocorr_raw (0.983) and signal_turnover_ann (34.1) indicate very slow signals. The model relies heavily on momentum and mean-reversion with intense smoothing. Shift towards microstructure-based alpha.
- The martin_recency is negative (-2.977), indicating inconsistent performance across recent years. The current regime_mod and regime_gate are too static; introduce dynamic sensitivity to macro-regime shifts.
- Introduce an interaction with overnight volume to distinguish between liquidity-driven gaps and news-driven information events.

## Concrete changes from the parent
1. **Reduced final smoothing window from 20 to 10 days and replaced EMA with a faster decay profile.** — This increases signal responsiveness and lowers the raw factor autocorrelation, capturing smaller-scale alpha bursts more effectively.
2. **Introduced an volume-weighted overnight gap interaction in gap_alpha calculation.** — By scaling the gap by relative overnight volume, we filter transient liquidity-driven movements and focus on genuine information-gaps, improving signal quality.
3. **Replaced static regime modulation with a more dynamic sensitivity check on USDRUB volatility.** — This allows the factor to automatically dampen exposure during periods of high currency volatility, improving the consistency of performance across different market regimes.

