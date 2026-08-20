# Factor `dd780639` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`be08b9aa`; explore=`a0d9fd2c`; inspirations=`cf1fd631`, `d7afff91`

## Why this mutation
I am introducing a macro-conditioned regime filter using USDRUB trends to modulate exposure, addressing style-crowding by diverging from pure momentum/reversal. To tackle the high turnover, I incorporated DECAYLINEAR smoothing and extended the EMA windows to improve the signal's information horizon.

## Insights used
- style_diversification
- turnover_optimization
- signal_neutralization

## Concrete changes from the parent
1. **Integrated a macro-regime filter based on USDRUB trends to modulate signal exposure.** — Adding exogenous macro-conditioning reduces reliance on pure equity style factors, helping steer away from the style-crowded 'momentum/reversal' region (style_max_corr_raw=0.732).
2. **Replaced short-term 5-day decay with a 40-day DECAYLINEAR smoothing window.** — High annual turnover (78.8) significantly penalizes fitness; extending the smoothing window improves signal stability and reduces trading costs.
3. **Expanded the residual momentum EWM window from 60 to 120 days.** — Slow, sustained trends are more robust to noise than fast 60-day signals; longer windows capture structural momentum more effectively.

