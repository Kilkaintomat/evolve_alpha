# Factor `f62dea91` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`39977272`; explore=`2c5512ac`; inspirations=`3f6bbff0`, `5f69cdb7`

## Why this mutation
I am addressing high turnover by significantly increasing the smoothing window while introducing a Corwin-Schultz microstructure spread estimator to improve alpha quality and independence (lowering style_max_corr). This balanced approach stabilizes the signal for lower costs while enriching the cross-sectional information set.

## Insights used
- turnover_reduction
- microstructure_mechanism
- alpha_optimization

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window to 180 bars.** — The previous 80-bar window was insufficient, causing excessive turnover (228.8). A longer window enforces structural persistence and lowers the turnover penalty, improving fitness.
2. **Incorporate a Corwin-Schultz spread proxy based on daily high/low ratios.** — This liquidity-based anomaly captures microstructure reversals independent of pure price-VWAP signals, improving alpha diversity and lowering style correlation.
3. **Apply relative turnover-rank scaling to final alpha.** — Biasing the ranking towards high-turnover liquid names ensures the alpha captures institutional-grade information, enhancing the RankIC edge.

