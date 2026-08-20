# Factor `69a9b5e1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`126ee3a3`; explore=`88f744ca`; inspirations=`7db9a610`, `8246fa4c`

## Why this mutation
I am introducing a macro-conditioned regime filter using USDRUB trends to modulate the microstructure-based alpha, addressing the strategy's sensitivity to market context. Simultaneously, I am increasing the smoothing decay window and utilizing a rank-based volatility adjustment to dampen noise, directly mitigating the turnover and drawdowns observed in recent generations.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [volatility_scaling][fragile][medium]

## Concrete changes from the parent
1. **Integrated an FX-trend regime filter by multiplying the alpha signal by the sign of the USDRUB rolling trend (20-day).** — This macro-conditioning helps the factor adapt to regime-dependent liquidity behavior, reducing exposure when FX-driven shocks destabilize the microstructure friction signals.
2. **Increased signal smoothing by extending the DECAYLINEAR window from 40 to 60 days.** — Extending the window reduces excessive signal churning (high turnover), which was identified as a key bottleneck to improving the net-of-cost fitness.
3. **Replaced TS_STD volatility scaling with a rank-based normalization of the alpha signal.** — Using a rank-based scale (via SCALE) instead of raw standard deviation prevents extreme volatility bursts in illiquid names from blowing out the signal, enhancing stability across the cross-section.

