# Factor `f500cedc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`76236a91`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `98ea55f3`

## Why this mutation
The current mechanism suffers from high turnover and inconsistent risk-adjusted performance due to aggressive, short-window signal processing. I am introducing a dual-layer smoothing approach, moving from a single EMA to a composite of a responsive short-term trend and a slow-moving liquidity filter, while conditioning the signal on a macro-regime volatility damper to improve consistency.

## Insights used
- High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- The negative martin_recency (-3.826) suggests inconsistent performance across time regimes. Introduce a macro-regime filter (e.g., USDRUB or RUONIA trend) to deactivate the signal during unfavorable market regimes.
- Replace the simple 20-day volatility scaling (TS_STD) with a longer-term risk measure (e.g., 60-day) to prevent the alpha from being dominated by transient volatility spikes.

## Concrete changes from the parent
1. **Implemented a dual-layer signal smoothing structure: combined a responsive 20-day trend with a 120-day EMA to balance signal recency with turnover cost reduction.** — High turnover was the primary drag on fitness. By using a multi-scale decay approach, the factor maintains responsiveness to recent price action while filtering out transient market noise that drives excessive churn.
2. **Integrated a macro-regime volatility damper using 60-day USDRUB and IMOEX volatility rolling statistics.** — Performance was regime-dependent (inconsistent Martin ratio). Normalizing the signal by 60-day rolling volatility prevents the model from attempting to trade during high-volatility, low-signal-to-noise macro regimes.

