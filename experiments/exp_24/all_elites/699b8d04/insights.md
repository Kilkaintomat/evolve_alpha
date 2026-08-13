# Factor `699b8d04` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`619733cd`; explore=`545eb70b`; inspirations=`1a3ad880`, `18df6185`

## Why this mutation
I am replacing the excessive 252-day EMA with a more reactive 60-day window to reduce signal lag, while simultaneously introducing a Corwin-Schultz spread estimator to better condition liquidity. These changes address the harmful high-turnover/low-autocorrelation issues while diversifying the alpha mechanism away from pure price momentum.

## Insights used
- Factor uses 252-day EMA smoothing, driving factor_autocorr_raw to 0.998. This excessive persistence locks the ranking, reducing reaction to new information and increasing style_max_corr to 0.883 (high crowding). Reduce EMA window.
- Add a microstructure component like the Corwin-Schultz spread estimator (high/low ratios) to better condition the liquidity weight, as current Amihud is too correlated with pure price momentum.
- The 252-day Amihud and rel_vol windows are too long, diluting sensitivity to recent liquidity regime shifts. Reduce these to 60-day windows to match the liquidity criteria used in sector selection.

## Concrete changes from the parent
1. **Reduced smoothing and lookback windows for microstructure components to improve signal reactivity; specifically reduced EMA from 252 to 60 days and Amihud/Volume windows from 252 to 60 days.** — High-persistence (252-day) windows were causing overfitting to obsolete regimes and excessive turnover. Shortening these windows allows the signal to capture contemporary liquidity and price-volume shifts faster.
2. **Integrated a Corwin-Schultz spread proxy (based on High/Low price ratio) into the liquidity conditioning weight.** — The original Amihud proxy was highly correlated with momentum. Adding a pure microstructure proxy (spread) diversifies the alpha source and improves the style-distinctiveness of the factor.

