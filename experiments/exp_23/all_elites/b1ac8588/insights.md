# Factor `b1ac8588` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`511177cb`; explore=`0df0c3c7`; inspirations=`7d7e9a87`, `82b0e68f`

## Why this mutation
This mutation preserves the structural strength of the volume-weighted VWAP divergence mechanism while addressing the identified weaknesses in Martin ratio and style correlation. By incorporating a Parkinson range volatility scalar and an overnight gap feature, we introduce independent information sources that improve risk-adjusted returns and diversify the factor's signal alpha.

## Insights used
- Martin_recency (-3.002) is negative, suggesting poor consistent performance across time. Introduce a volatility-scaling term (e.g., divide by TS_STD) to penalize high-drawdown episodes.
- Incorporating the ratio of (Open/Close_prev) vs (Close/Open) could provide a new, independent information source not currently captured by the 40-bar trend trend_component.
- Exploring Parkinson range volatility (high-low) may provide more stable scaling and better risk-adjusted returns

## Concrete changes from the parent
1. **Implemented a Parkinson range volatility scalar to replace standard deviation volatility scaling.** — Parkinson volatility (using High and Low prices) provides a more robust estimate of intraday price range variations compared to standard deviations of daily returns, which helps stabilize the factor during market stress and improves consistency (Martin ratio).
2. **Integrated an overnight gap return component as an independent alpha source.** — Overnight price action often captures information distinct from intraday trends; including the ratio of overnight returns vs. intraday returns decorrelates the factor from pure momentum, lowering style correlation.

