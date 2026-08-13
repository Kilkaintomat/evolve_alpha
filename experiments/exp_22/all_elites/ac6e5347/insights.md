# Factor `ac6e5347` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e226bb7c`; explore=`ae30a5f4`; inspirations=`2637fe20`, `76c21ba3`

## Why this mutation
I am replacing the identified momentum-heavy clone mechanism with a distinct cross-sectional lead-lag relationship conditioned on liquidity. This approach addresses style crowding by replacing simple return-momentum with a structural info-diffusion metric, while reducing turnover via a rank-based liquidity gate.

## Insights used
- High style_max_corr (0.728) indicates reliance on standard momentum/reversal clones. Replace residual momentum components with macro-conditioned tilts like USDRUB-beta or Brent-trend interaction to achieve genuine alpha independence.
- Signal turnover (31.3) is too high, leading to significant regularizer penalty. The 20-day EMA smoothing is insufficient. Implement a slower decay or rank-based thresholding to lower turnover while preserving predictive power.
- The overnight gap strategy (o/c.shift(1)-1) is a common style. Replace this with a lead-lag cross-correlation component between liquidity-weighted stocks to capture information diffusion across the cross-section.

## Concrete changes from the parent
1. **Replaced return-based momentum with a lead-lag cross-correlation between lagged market returns and current stock returns, adjusted for liquidity.** — This targets information diffusion (lead-lag) rather than pure price momentum, reducing style crowding and improving signal independence from standard momentum clones.
2. **Implemented a volatility-gated rank-based liquidity filter (Amihud) to replace the linear combination of momentum components.** — Liquidity-gated signals provide higher robustness in the MOEX cross-section, and using rank-based weighting stabilizes the factor distribution against extreme price shocks, directly addressing the high turnover and instability issues.

