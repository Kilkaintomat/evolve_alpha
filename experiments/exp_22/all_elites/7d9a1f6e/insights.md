# Factor `7d9a1f6e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26662550`; explore=`653beeb9`; inspirations=`d6dca84c`, `0cdffd80`

## Why this mutation
This model addresses high turnover and low RankIC by replacing the lagging correlation-based approach with a more responsive price-volume pressure signal. It uses intraday gap-returns combined with relative VWAP deviation to better identify liquidity-driven execution pressures, while applying a shorter DECAYLINEAR to enhance responsiveness to alpha decay.

## Insights used
- The current factor mimics a short-term price-volume correlation anomaly. High signal turnover (128.2) reduces fitness significantly.
- Introduce intraday gap (open - prev close) into the intraday return component.
- Replace with volume-weighted average price (VWAP) deviation: (close-vwap)/vwap to capture price-volume execution pressure instead of simple flow shocks.

## Concrete changes from the parent
1. **Integrated intraday gap returns and relative VWAP deviation to compute a price-volume pressure signal.** — Shifting from simple price-volume correlation to a pressure-based model captures microstructure friction more directly, reducing reliance on slow channel-based indicators.
2. **Reduced the smoothing window and introduced a non-linear responsive component.** — Shortening the decay window improves sensitivity to short-term alpha decay, which is essential to avoid the turnover/responsiveness trade-off identified in the lineage.

