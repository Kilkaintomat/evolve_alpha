# Factor `50543880` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`8fefb0b8`; explore=`fa22de3e`; inspirations=`d6dca84c`, `2ab1da82`

## Why this mutation
The previous momentum-based mechanism was style-crowded and overly slow, leading to high turnover and low residual alpha. By introducing a microstructure-focused mechanism based on the Corwin-Schultz spread proxy combined with abnormal volume, we shift the alpha capture from simple momentum to liquidity-risk premia, aiming to improve RankIC and beta-neutral book performance.

## Insights used
- [strategy_mutation] (harmful) (high): B2 net PnL is negative (-0.5731) and Sharpe is poor (-1.227), indicating the factor fails to extract residual alpha. Replace the price-channel component with a microstructure measure like Corwin-Schultz spread.
- [strategy_mutation] (beneficial) (high): Introduce volume-based anomalies: multiply the current trend by the ratio of current volume to 60-day median volume (abnormal volume) to modulate price signals by strength of conviction.
- [threshold_tuning] (fragile) (medium): Factor exhibits high autocorrelation (0.989) and slow decay (37.3). Shorter windows or decay functions (e.g., DECAYLINEAR) instead of static SLOPE_T windows could improve responsiveness and potentially boost RankIC.

## Concrete changes from the parent
1. **Replaced the legacy price-trend SLOPE_T mechanism with a Corwin-Schultz liquidity spread proxy, normalized by abnormal volume.** — Moving from a high-correlation price-trend to a liquidity-based microstructure measure reduces style crowding and targets persistent market frictions that are less saturated in the current archive.
2. **Implemented abnormal volume modulation by dividing volume by its 60-day moving average.** — Abnormal volume acts as a filter to confirm the conviction behind specific price movements, helping to isolate genuine liquidity shocks from noise, which improves the precision of the factor's cross-sectional ordering.

