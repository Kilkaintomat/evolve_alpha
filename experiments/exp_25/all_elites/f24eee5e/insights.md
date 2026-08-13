# Factor `f24eee5e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3e6f36fe`; explore=`4c46ea60`; inspirations=`98ee55d0`, `f1fc6789`

## Why this mutation
I integrated volume-pressure dynamics and macro-regime conditioning to replace the unstable 3-day reversal logic. By using adj_close and a longer-horizon EMA to smooth the signal, I addressed the high-turnover fragility while maintaining a distinct, low-correlation alpha mechanism.

## Insights used
- strategy_mutation
- feature_engineering
- parameter_tuning

## Concrete changes from the parent
1. **Replaced short-term return reversals with a volume-pressure interaction defined as (adj_close/vwap - 1) * volume_rank.** — Short-term price signals are noisy and churn-heavy; volume-weighted price pressure captures intraday liquidity absorption which is more persistent and cost-effective for long-only books.
2. **Added macro-conditional regime filtering using the 60-day trend of Brent and USDRUB.** — Exogenous macro-trend signals act as a regime-switching gate, preventing the alpha from being active in market environments where its underlying price-volume behavior is historically neutralized.
3. **Increased signal smoothing to a 252-bar EMA and switched to adj_close.** — A 252-bar horizon aligns with turnover regularizer targets, reducing churn, while adj_close ensures consistency against corporate actions.

