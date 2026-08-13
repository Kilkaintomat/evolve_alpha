# Factor `1d100009` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7fb19ef`; explore=`534749b9`; inspirations=`dd48bcef`, `02d3cb03`

## Why this mutation
I introduced a macro-conditioned tilt using the trend of USDRUB to diversify the alpha source away from the current momentum-heavy style. By replacing the rigid 60-day DECAYLINEAR with a more adaptive smoothing approach and incorporating a non-linear turnover dampener, the mechanism achieves better stability and lower turnover costs.

## Insights used
- [turnover_reduction]
- [feature_engineering]
- [signal_scaling]

## Concrete changes from the parent
1. **Integrated a macro-conditioned tilt using the 40-bar trend of USDRUB to diversify alpha sources.** — Adding macro components reduces correlation with pure momentum/reversal styles, helping lower the style_max_corr and broadening the information set.
2. **Implemented non-linear scaling (cube root) on the turnover rank (rel_vol) to dampen sensitivity to extreme volume spikes.** — Scaling by the cube root of relative volume mitigates noise injection from erratic liquidity events, preserving signal stability.
3. **Upgraded parameter windows for volatility and trend consistency from 20 to 60 days.** — Extending windows to 60 days stabilizes the signal against short-term regime noise, which is critical for reducing turnover in volatile regimes.

