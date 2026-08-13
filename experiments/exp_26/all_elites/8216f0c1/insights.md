# Factor `8216f0c1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`52da54b4`; explore=`c49901ce`; inspirations=`41b2adb7`, `fb42616f`

## Why this mutation
Acting on the harmful high churn (119.4) and fragile Martin_recency, I implemented a Parkinson range vol-adjustment and extended the smoothing horizon to force persistence. I also refined the Amihud liquidity gate by extending its lookback to 60 days, ensuring the liquidity filter is as robust as the conviction component.

## Insights used
- turnover_reduction
- risk_management
- liquidity_tuning

## Concrete changes from the parent
1. **Replaced the global market volatility gate with a per-stock Parkinson range relative vol-scaling.** — Parkinson range (High-Low) provides a more granular, stock-specific measure of volatility than market-level metrics, allowing the factor to naturally down-weight names experiencing idiosyncratic spikes.
2. **Extended DECAYLINEAR smoothing from 60 to 126 bars and Amihud median lookback from 20 to 60 bars.** — Lengthening these windows stabilizes the signal path and reduces churn, which directly addresses the excessive turnover regularizer drag identified in the family tree.

