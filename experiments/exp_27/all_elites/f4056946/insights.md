# Factor `f4056946` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5fc6066c`; explore=`712f274a`; inspirations=`def4d358`, `8b06de60`

## Why this mutation
I integrated a long-horizon structural momentum signal to replace the noisy short-term microstructure, combined with a turnover-reducing EMA to address the signal-turnover penalty. By using a regime-conditioned sign flip based on the USDRUB trend, the factor gains macro-alignment, which historical evidence suggests decorrelates factors from crowded momentum styles.

## Insights used
- High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- The FX trend interaction (residual_alpha * fx_trend) is noisy. Replace with a regime-conditioned switch using SIGN(fx_trend) to amplify signal directionality only when FX momentum is strong.
- Introduce a liquidity-weighted tilt using turnover volume to prioritize names with lower market impact, improving the selection_pnl by reducing slippage.

## Concrete changes from the parent
1. **Replaced short-term microstructure signal with a 60-bar decay-weighted VWAP mean-reversion factor, and applied a 5-day EMA to the final output for turnover stabilization.** — High turnover penalized the fitness score previously; longer decay windows and smoothing effectively reduce churn without sacrificing the core predictive signal of price-volume imbalance.
2. **Implemented a regime-switching mechanism using the sign of a 60-day FX trend to condition the signal directionality.** — Multiplicative interaction with raw macro series is too noisy; using a SIGN-based switch creates a robust directional filter that adapts to the prevailing macro regime.
3. **Added a liquidity-based tilt using the inverse of relative turnover volume.** — Scaling by liquidity volume helps suppress noise in illiquid names and prioritizes higher-turnover stocks, which generally exhibit lower slippage in institutional book execution.

