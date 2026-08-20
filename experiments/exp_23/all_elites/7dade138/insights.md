# Factor `7dade138` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6b0a8eb3`; explore=`c60b8228`; inspirations=`342929e0`, `ae3b3b6a`

## Why this mutation
Combining the microstructure insights of gap alpha and Corwin-Schultz spreads with an improved liquidity gating mechanism to enhance alpha signal quality and reduce drawdown impact. The strategy focuses on balancing responsiveness (lower EMA smoothing) with structural stability (rank-based normalization) to mitigate turnover regularizer penalties while maintaining high RankICIR.

## Insights used
- High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs.
- Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.
- The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.

## Concrete changes from the parent
1. **Implemented dynamic sigmoid liquidity gating using a 252-day trailing percentile threshold.** — This adapts the liquidity filter to market-wide regimes rather than using a static relative threshold, which improves stability during volatility spikes and reduces turnover costs for illiquid names.
2. **Augmented residual momentum with an Amihud liquidity-beta decay interaction.** — By scaling the momentum signal by the interaction of liquidity risk and market beta, we differentiate the strategy from crowded pure-momentum factors and improve style-max-corr.
3. **Reduced smoothing EMA window from 5 to 3 and enforced rank-based normalization.** — Increased reactivity to recent regime shifts while using rank normalization to bound the signal, effectively reducing drawdown impact and improving ICIR stability.

