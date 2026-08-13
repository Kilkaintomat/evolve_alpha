# Factor `1cfd1f1d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`4a0a303e`; explore=`ee19acfc`; inspirations=`372753ca`, `1f5e5aa4`

## Why this mutation
The current momentum and volume-only strategies are highly redundant and style-correlated. I am replacing them with a microstructure-driven mechanism that calculates the ratio of the daily price range (high-low) to the dollar volume (value), normalized cross-sectionally. This targets liquidity-based anomalies and macro-sensitive turnover patterns, moving away from simple trailing averages.

## Insights used
- strategy_mutation [beneficial] [high]: Implement an overnight vs intraday decomposition using 'open' versus 'close'.
- mechanism_redundancy [harmful] [high]: The factor uses a simple trailing moving average of volume (value), resulting in near-perfect correlation (0.993) with existing style anchors.
- strategy_mutation [beneficial] [medium]: Utilize 'high' and 'low' to compute Parkinson volatility or Corwin-Schultz spread.

## Concrete changes from the parent
1. **Replaced simple trailing averages with a cross-sectional Z-score of the intraday return range normalized by liquidity.** — Simple moving averages of price or volume are style-saturated. Using the ratio of (High-Low) / AdjustedClose as a proxy for intraday volatility, balanced by the turnover ratio (Volume / Value), creates a non-canonical, liquidity-sensitive signal that is less prone to style clustering.

