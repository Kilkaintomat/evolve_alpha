# Factor `87d6c2f4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5fc6066c`; explore=`e90ddb9b`; inspirations=`def4d358`, `1749b4cc`

## Why this mutation
The previous implementation suffered from excessive turnover and a loss of predictive signal due to over-smoothing and ineffective volatility normalization. By implementing a non-linear interaction between relative price pressure and a liquidity-conditioned trend-following regime, this version targets both the 3bp trading cost structure and the need for beta-neutral idiosyncratic alpha.

## Insights used
- High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- The FX trend interaction (residual_alpha * fx_trend) is noisy. Replace with a regime-conditioned switch using SIGN(fx_trend) to amplify signal directionality only when FX momentum is strong.
- Introduce a liquidity-weighted tilt using turnover volume to prioritize names with lower market impact, improving the selection_pnl by reducing slippage.

## Concrete changes from the parent
1. **Replaced the linear price pressure with a liquidity-conditioned, regime-switched alpha mechanism using SIGN-based FX trend amplification.** — Linear combinations often fail to capture regime-dependent behavior; using SIGN(FX_trend) forces the signal to align with the macro environment, reducing noise and improving directional consistency.
2. **Implemented a liquidity-weighted liquidity-adjustment factor using turnover ratio to favor high-liquidity names.** — Weighting by turnover ratio (turnover / median turnover) ensures the final factor ranking prioritizes names with deeper liquidity, directly addressing the slippage and selection_pnl deterioration in the beta-neutral book.
3. **Increased the smoothing window to 90 bars using DECAYLINEAR to stabilize factor churn.** — The 185.9 turnover rate suggested the previous smoothing was insufficient. Extending the window to 90 bars aligns the signal horizon with the 3bp execution cost structure, reducing regularizer penalties.

