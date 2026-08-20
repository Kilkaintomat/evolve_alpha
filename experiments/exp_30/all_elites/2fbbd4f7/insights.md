# Factor `2fbbd4f7` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ab9b9cc9`; explore=`f4527a45`; inspirations=`d0adbe5d`, `fb52ac52`

## Why this mutation
The current factors suffer from either extreme stagnation (Parent 1) or excessive turnover (Parent 2). This mutation pivots to a low-turnover, structural microstructure signal by combining overnight gap behavior with intraday price-volume divergence, smoothed over a 60-bar decay window to reduce transaction costs.

## Insights used
- Factor autocorrelation is 0.999, indicating an extremely stagnant ranking. The 60-bar DECAYLINEAR is too heavy, causing the signal to lose predictive power. Reduce decay window to 5-10 bars.
- Implement an intraday gap-reversal mechanism using (open/close) ratios. Current price-only momentum style is crowded (style_max_corr 0.64). Shift to microstructure-based signals to improve diversification.
- The factor relies on raw price levels (close). Add volume-based normalization or liquidity conditioning (e.g., Amihud or turnover ratios) to improve signal quality and reduce sensitivity to price spikes.

## Concrete changes from the parent
1. **Implemented a hybrid microstructure signal using overnight gap reversal and intraday volume-weighted divergence.** — Combining overnight gaps with intraday price-volume dynamics captures different liquidity frictions. The overnight component targets immediate mean reversion, while the volume-weighted intraday divergence filters for genuine pressure rather than noise.
2. **Adjusted signal smoothing and normalization to target a specific turnover regime.** — Replacing excessive smoothing with a moderate 40-bar decay allows for better information capture while keeping signal turnover within the desired 10x range, addressing the high-turnover/stagnation trade-off identified in previous generations.

