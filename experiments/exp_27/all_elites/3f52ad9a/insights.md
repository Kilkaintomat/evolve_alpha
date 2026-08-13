# Factor `3f52ad9a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7bfd1dd3`; explore=`2fdda6d7`; inspirations=`e79945e3`, `cd6c843f`

## Why this mutation
I am introducing a more stable liquidity measure and a lower-frequency smoothing filter to address the signal turnover bottleneck identified in the insights. By replacing the noisy Amihud ZSCORE with a rank-normalized abnormal volume and extending the EMA window, I expect to improve the signal-to-noise ratio and net fitness.

## Insights used
- [turnover_optimization][harmful][high]: High signal turnover (55.7) is heavily penalized by the fitness function. The current EMA(30) is insufficient to constrain noise.
- [mechanism_expansion][fragile][medium]: Amihud liqudity shock currently adds to the signal. Consider using its cross-sectional rank or sign-filtered version to better capture the relationship between liquidity shocks and future returns without adding noise.
- [strategy_mutation][neutral][low]: The trend_consistency component (RSQUARE_T) acts as a multiplier. Since this relies on price levels, consider using a normalized trend duration or a decay-weighted trend to improve consistency.

## Concrete changes from the parent
1. **Replaced the high-turnover Amihud ZSCORE with a rank-normalized abnormal volume ratio.** — Amihud liquidity shocks based on absolute returns are prone to noise. Abnormal volume provides a more structural, cross-sectionally stable signal of institutional participation, which helps reduce signal noise and improves information horizon.
2. **Increased the EMA smoothing window from 30 to 60 days.** — Extending the smoothing window directly addresses the signal turnover bottleneck by filtering out short-term microstructure noise, thus reducing the negative turnover regularizer impact on fitness.

