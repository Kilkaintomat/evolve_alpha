# Factor `0233c613` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3a2fef9f`; explore=`5c40170c`; inspirations=`6aed8cd9`, `75fb3333`

## Why this mutation
This mutation preserves the microstructure-aware signal structure while introducing a robust, slower-decay mechanism to mitigate the identified high-turnover failure mode. By replacing the erratic volatility normalization and adding a macro-conditioned trend filter, we aim to improve both the information horizon and the stability of the long-only book.

## Insights used
- The 120-bar DECAYLINEAR smoothing is excessive for a strategy aiming for higher turnover efficiency.
- Introduce an overnight vs intraday decomposition by explicitly separating the gap signal from the pressure (intraday) signal.
- The factor ignores market-wide macro context. Incorporate a market-regime filter by multiplying by the sign of the 5-day IMOEX trend.

## Concrete changes from the parent
1. **Replaced the high-turnover 120-bar DECAYLINEAR decay with a moderated 40-bar smoothing window, providing a better balance between signal persistence and responsiveness.** — High autocorrelation and excessive turnover regularizer penalties in preceding versions indicated that the 120-bar window was too sluggish; 40 bars aligns better with empirical information decay horizons while still keeping turnover costs manageable.
2. **Introduced a macro-contextual regime filter using the 5-day IMOEX trend sign to condition the alpha generation.** — Conditioning the factor on broader market trends helps avoid contrarian signals during strong directional regimes, improving the sortino ratio and overall trend-consistency of the book.
3. **Separated the gap-based overnight signal from intraday price-pressure, utilizing a non-linear sign-preserving power transform on the combined signal.** — Explicit decomposition prevents the blurring of information that carries over across the auction, while the POWER transform emphasizes high-conviction events without introducing extreme outsized noise.

