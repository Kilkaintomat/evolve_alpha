# Factor `de612d3e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fefb0b8`; explore=`26662550`; inspirations=`d6dca84c`, `c021bc42`

## Why this mutation
This model synthesizes price-volume interplay with microstructure liquidity signatures by combining a liquidity-adjusted momentum signal with an abnormal volume modulation. By replacing static momentum with a decay-smoothed liquidity-conviction ratio, we improve signal persistence and reduce transaction cost penalties inherent in high-turnover models.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted momentum signal using the Corwin-Schultz spread proxy to normalize returns by trade cost noise.** — Normalizing returns by microstructure noise (spread proxy) isolates genuine price trends from liquidity-driven volatility, improving the signal's information quality relative to raw price returns.
2. **Implemented abnormal volume modulation by scaling the momentum signal with the ratio of short-term to medium-term volume.** — Scaling by abnormal volume (volume conviction) ensures that only trends supported by significant liquidity shifts are preferred, which historical lineage shows enhances predictive conviction.
3. **Applied DECAYLINEAR smoothing to the final signal to target a lower turnover profile, addressing high churn concerns.** — Smoothing the final signal using DECAYLINEAR (40-day horizon) stabilizes the cross-sectional ranking to reduce turnover-induced fitness erosion while maintaining trend persistence.

