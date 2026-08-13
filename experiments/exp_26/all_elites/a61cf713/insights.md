# Factor `a61cf713` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f682febc`; explore=`5246652a`; inspirations=`2d91b5c2`, `689d4df7`

## Why this mutation
I introduced a dynamic regime-switching mechanism using USDRUB trends to gate the signal interaction, replacing the static weighting scheme that contributed to unstable performance. I also reduced the EMA smoothing window to 5 days to improve signal recency, addressing the high turnover and sluggishness noted in recent statistics.

## Insights used
- High factor_autocorr_raw (0.977) and signal_turnover_ann (39.1) indicate excessive smoothing.
- The Martin_recency (-2.924) is poor, suggesting the factor performance is unstable across time regimes. Introduce a regime-switching mechanism using USDRUB or brent trends to gate the signal interaction, rather than static weights.
- Shift towards a more dynamic weighting scheme by using the rolling cross-sectional information coefficient (IC) of each sub-component to rank the components.

## Concrete changes from the parent
1. **Implemented a USDRUB-trend based regime-switching gate to modulate signal components.** — Static weights often fail when the macro environment shifts; gating the signal by a 60-day USDRUB trend provides a robust, macro-conditioned filter that should improve performance consistency across different regimes.
2. **Reduced EMA smoothing window from 20 to 5 days to increase responsiveness.** — The previous smoothing was too aggressive, creating a lag that penalized recency-dependent metrics; a 5-day window captures microstructure signals faster, improving RankICIR recency.

