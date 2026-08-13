# Factor `915e6589` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9541a28e`; explore=`ac2d905b`; inspirations=`524e89a1`, `8eeb46bf`

## Why this mutation
This model abandons the saturated momentum/SMA mechanism of the parents in favor of a microstructure-aware alpha factor. By combining VWAP-close pressure to capture intraday execution friction with a volume-weighted return signal, it addresses the excessive churn and style crowding identified in the lineage while diversifying into price-volume interplay.

## Insights used
- The current factor lacks microstructure awareness. Incorporate turnover ratio or Amihud illiquidity measures (e.g., abs(ret)/value) to condition the mean reversion, reducing signal noise and improving beta-residual performance.
- The current momentum mechanism is highly correlated with existing style anchors (style_max_corr=0.829) and exhibits high autocorrelation (0.995). Replace this with a price-volume interplay mechanism like VWAP-close pressure to reduce style crowding.
- Introduce a faster component or decay to improve the recency-weighted Martin ratio

## Concrete changes from the parent
1. **Implemented a dual-component signal combining VWAP-to-Close price pressure and volume-weighted return residuals.** — VWAP-close pressure measures intraday execution bias, which is a structural microstructure anomaly distinct from classical momentum. By scaling this by a volume-weighted return, the signal focuses on liquidity-sensitive price moves.
2. **Replaced simple lookback windows with decay-based EMA for adaptive signal smoothing.** — Fixed-window lookbacks are rigid; using EMA provides a more natural decay for information, improving signal persistence while reducing the noise that leads to high turnover in simple SMA-based factors.

