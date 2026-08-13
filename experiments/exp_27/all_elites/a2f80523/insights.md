# Factor `a2f80523` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`372753ca`; explore=`4a0a303e`; inspirations=`afa901a8`, `ee19acfc`

## Why this mutation
The mutation shifts from pure price-momentum to a liquidity-weighted microstructure signal, incorporating volume and range to improve beta-neutral skill. By introducing volume-weighted price spreads and normalizing via ZSCORE, we reduce reliance on raw price trends and address the identified style-crowding and turnover issues.

## Insights used
- The current MACD-style momentum on price returns is highly correlated with style anchors (style_max_corr=0.738). Replace with microstructure indicators like VWAP-price divergence to reduce style crowding.
- Factor autocorrelation (0.986) is too high, leading to excessive turnover (29.9). Use longer decay or lower-frequency smoothing (EMA instead of SMA) to lower churn.
- The factor relies solely on close price returns. Incorporate 'volume' or 'turnover' data to capture liquidity-based anomalies, which are currently underexploited in this program.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned microstructure signal using the ratio of volume to price range (High-Low) and EWMA-smoothed VWAP divergence.** — Moving to a volume-conditioned metric addresses the style crowding of simple price momentum while leveraging liquidity-based anomalies which typically exhibit better beta-residual persistence.
2. **Replaced simple MACD-style smoothing with ZSCORE-normalized EWMA components.** — ZSCORE normalization improves cross-sectional dispersion, while EWMA smoothing provides a more robust decay profile than SMA, effectively managing turnover and signal lag.

