# Factor `ed38d450` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba181412`; explore=`0ce8174a`; inspirations=`19db83bc`, `72c92738`

## Why this mutation
I am addressing the high turnover and liquidity concerns by replacing the arbitrary 0.9-1.1 clip with a robust rank-based microstructure signal and introducing Amihud liquidity scaling. By increasing the decay profile of the trend consistency component, I reduce signal churn while maintaining the structural alpha captured by the Parkinson consistency mechanism.

## Insights used
- High signal turnover (45.5) compared to the archive target (<10) suggests the 252-day EMA is insufficient. Increase persistence by compounding long-term decay or using lower-frequency signals.
- Introduce a new microstructure mechanism: Amihud liquidity or Corwin-Schultz spread estimates. Currently, the signal ignores transaction cost efficiency, which is vital for the 50-name cross-section.
- The 0.9-1.1 clip on overnight gaps is arbitrary. Replace with a dynamic quantile-based capper to ensure the signal captures real information rather than extreme outliers during low-liquid windows.

## Concrete changes from the parent
1. **Replaced hard-coded clipping on overnight gaps with a rank-based normalization to ensure relative signal stability.** — Hard thresholds fail in volatile markets; rank-based transformation preserves ordinal information while preventing outliers from dominating the cross-section.
2. **Introduced Amihud-style liquidity scaling to suppress signals in names with high execution cost.** — The book performance suffers from trading illiquid names; penalizing names with high price-impact relative to volume improves execution quality and reduces net turnover.
3. **Increased the persistence of the trend component by extending the DECAYLINEAR window to 360 days.** — Longer-term smoothing reduces signal churn (autocorrelation), directly lowering the turnover regularizer and improving the fitness metric.

