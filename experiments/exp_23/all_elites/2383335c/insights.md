# Factor `2383335c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3be4629f`; explore=`e1c40b14`; inspirations=`6b0a8eb3`, `a6fd7e09`

## Why this mutation
I am replacing the overly rigid 250-bar momentum with a more agile volatility-normalized momentum (using a 90-day window) and introducing a dedicated Amihud-illiquidity factor to address microstructure risk. This balances the shift toward faster, non-crowded signals while maintaining the proven stability of the Corwin-Schultz microstructure filter.

## Insights used
- Factor relies heavily on 250-bar momentum (DECAYLINEAR), which faces high style_max_corr (0.823). Replace momentum with a volatility-weighted cross-sectional ranking to diversify away from style overcrowding.
- Integrate 'Amihud Illiquidity' (abs(ret)/value) to better capture the liquidity-risk premium and improve RankIC.
- Martin_recency is -2.71, indicating recent performance degradation. The signal is likely overfitted to older market cycles; re-calibrate the lookback window of the trend components to 90 days.

## Concrete changes from the parent
1. **Shortened momentum lookback from 250 to 90 bars and introduced Amihud illiquidity weighting.** — Reducing the lookback window improves responsiveness to recent market regimes (addressing the poor martin_recency), while adding Amihud-based illiquidity weighting captures a distinct alpha source rather than just relying on pure price trends.
2. **Replaced static signal weights with an adaptive framework based on rolling volatility.** — Replacing static weights with rolling-standard-deviation-based normalization ensures that the factor components (gap, vwap, momentum) adaptively scale their influence based on recent volatility, preventing any single noisy component from dominating the signal.

