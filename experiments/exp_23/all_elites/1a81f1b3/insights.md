# Factor `1a81f1b3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c60b8228`; explore=`ae3b3b6a`; inspirations=`6b0a8eb3`, `90d0f314`

## Why this mutation
I am combining the structure of the high-performing parent with targeted improvements to reduce turnover and increase signal robustness. By lengthening the momentum decay and introducing a dynamic cross-sectional liquidity-beta interaction, I aim to lower turnover costs while preserving the alpha signal.

## Insights used
- High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.
- The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.

## Concrete changes from the parent
1. **Replaced static liquidity sigmoid gate with a dynamic 252-day trailing percentile threshold.** — Static thresholds fail when market-wide liquidity regimes shift. Dynamic percentile-based gating ensures that the signal stays adaptive to the current liquidity environment.
2. **Integrated an Amihud liquidity-beta interaction as a regime-stabilizer for momentum.** — Adding an Amihud-based interaction acts as a structural filter against high-cost, low-quality momentum trades, reducing style crowding and improving risk-adjusted returns.

