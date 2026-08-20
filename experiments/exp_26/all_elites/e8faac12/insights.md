# Factor `e8faac12` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`9a4448fb`; inspirations=`731c2539`, `4c2a085a`

## Why this mutation
I am replacing the overly rigid, high-turnover signal synthesis with a multi-scale adaptive mechanism that blends intraday microstructure pressure with a regime-aware volatility filter. By introducing multi-scale liquidity normalization and decaying the signal with a more responsive window, I aim to stabilize the rank signal and improve the recency-weighted metrics.

## Insights used
- The 60-bar EMA smoothing is excessive, leading to an extremely high rank autocorrelation (0.998). Reduce smoothing window to improve sensitivity to recent return regimes and increase rank signal turnover.
- The current alpha lacks an overnight vs. intraday gap decomposition. The gap_signal is only scaled by vol_rel; explicitly separating the overnight return leg from intraday VWAP pressure would enhance signal diversity.
- Current signal synthesis is purely additive. Replacing the raw summation with a non-linear interaction (e.g., SIGNEDPOWER or rank-based interaction) could better capture the non-linear relationship between liquidity and VWAP pressure.

## Concrete changes from the parent
1. **Implemented a dual-scale liquidity normalization (10 and 60 days) to replace the static 30-day window.** — Combining short-term and long-term liquidity averages helps the factor adapt to both fast microstructure shocks and sustained regime shifts in turnover levels.
2. **Decomposed the alpha signal into separate overnight (gap) and intraday (VWAP pressure) components with non-linear interaction.** — Separating the overnight drift from intraday mean reversion allows the model to capture orthogonal sources of alpha, and non-linear interaction (SIGNEDPOWER) improves tail sensitivity.
3. **Reduced EMA smoothing window to 20 days and introduced adaptive Parkinson volatility dampening.** — Lowering the smoothing window addresses the excessive rank autocorrelation, while Parkinson volatility provides a more robust, range-based risk filter than raw volume alone.

