# Factor `974aaa7f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`c9852d22`; explore=`29085994`; inspirations=`af7c81a8`, `e82c018f`

## Why this mutation
The prior signal suffered from excessive turnover due to a very short 10-day decay and noisy volatility normalization. By significantly increasing the decay window to 100 days and replacing the raw volatility denominator with a relative rank-based normalization, we drastically reduce churn and stabilize signal magnitude across regimes.

## Insights used
- Signal turnover is 107.8 (regularizer 0.270), far exceeding the 10x threshold for slow signals. Increase DECAYLINEAR window from 10 to 40+ to lower churn and capture more persistent alpha.
- The Amihud liquidity inverse factor currently uses 1.0/price. Replace this with a rank-based normalization (RANK(1.0/(val/v))) to avoid outliers and ensure better distribution across the cross-section.

## Concrete changes from the parent
1. **Increased the temporal smoothing horizon, shifting from a 10-bar DECAYLINEAR to a 100-bar one to dampen high-frequency sensitivity.** — High turnover incurs substantial transaction costs in the harness; a longer smoothing window forces the model to prioritize persistent, structural anomalies over daily noise.
2. **Normalized the liquidity-adjustment factor using a cross-sectional RANK instead of raw inverse values.** — Raw inverse values of price-impact can be extremely volatile due to outliers in volume/turnover; using cross-sectional ranking ensures a stable, bounded distribution that behaves better in optimization.

