# Factor `e69fe96e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61bac0fa`; explore=`df835657`; inspirations=`06d3619c`, `c91332cb`

## Why this mutation
I am introducing a liquidity-adjusted cross-sectional mean-reversion signal that replaces the rigid price-trend count. By synthesizing volume-weighted price deviation with a volatility-dampened trend slope, the model captures microstructure anomalies while maintaining robust risk management.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce a liquidity-beta mechanism (e.g., correlation of stock returns with market-wide turnover shocks) to replace simple price-counting, as current momentum is prone to style-clone rejection.
- [strategy_mutation][beneficial][medium]: The 'price-VWAP' deviation (c - vwap) currently uses a simple ratio. Incorporate volume-to-shares-outstanding (turnover) to scale this, capturing liquidity-induced price pressure anomalies rather than just raw mean-reversion.
- [strategy_mutation][fragile][high]: The negative martin_recency (-4.365) confirms poor risk-adjusted returns in recent regimes. Incorporate a trailing drawdown or Parkinson volatility constraint to penalize names with unstable price paths.

## Concrete changes from the parent
1. **Replaced simple price-trend momentum with a liquidity-weighted price-VWAP deviation factor.** — Moving away from price-based trend counting to a liquidity-scaled microstructure deviation directly targets the liquidity-induced price pressure anomaly, reducing style clustering (style_max_corr) and improving responsiveness to intraday shifts.
2. **Added Parkinson range volatility as a risk-based denominator to scale signal intensity.** — By incorporating the Parkinson range volatility, the factor implicitly penalizes names with wide, unstable price paths (high volatility), which directly addresses the poor martin_recency performance seen in the parent models.

