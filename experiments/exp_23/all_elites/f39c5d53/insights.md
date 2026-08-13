# Factor `f39c5d53` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6b0a8eb3`; explore=`c60b8228`; inspirations=`342929e0`, `ae3b3b6a`

## Why this mutation
Increased signal reactivity by reducing EMA smoothing and replaced the static volatility gate with a turnover-weighted constraint, addressing high autocorrelation and drawdown efficiency. Improved alpha differentiation by introducing an Amihud liquidity-beta interaction.

## Insights used
- High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- The Parkinson regime gate (ZSCORE(vol_proxy).clip(0, None)) heavily penalizes high volatility, but the negative Martin_recency suggests this isn't preventing drawdown. Introduce a turnover-weighted volatility constraint.
- Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 5 to 3 and integrated turnover into the volatility gating mechanism.** — Lowering the EMA window accelerates responsiveness to market regime shifts, addressing the high factor autocorrelation. Incorporating turnover into the volatility gate ensures that signal attenuation is proportional to market-wide trading friction.
2. **Augmented residual momentum with an Amihud liquidity-beta interaction.** — Liquidity-beta serves as a differentiator from standard momentum, capturing how sensitive specific stocks are to systematic changes in market liquidity, thereby reducing correlation with crowded momentum factors.

