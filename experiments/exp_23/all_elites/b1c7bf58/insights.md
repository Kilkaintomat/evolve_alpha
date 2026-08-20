# Factor `b1c7bf58` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0bb385b`; explore=`30734211`; inspirations=`9377f032`, `4226df26`

## Why this mutation
Used Parent 1 from Generation 9 as the base to preserve high-performing path-quality and residual momentum mechanisms while addressing turnover and Martin ratio issues identified in the insights. The refined model introduces a more responsive liquidity-beta filter and volatility term structure, replacing static ranking with dynamic volatility normalization to stabilize drawdown consistency.

## Insights used
- The signal has high turnover (147.7) and low autocorrelation (0.67), hurting fitness via the turnover penalty. Increase the decay of the final signal or introduce momentum-based smoothing to enforce persistence.
- Martin recency (-4.02) indicates poor consistency across time regimes despite positive net PnL. The strategy is likely regime-dependent. Incorporate macro-conditional weights (e.g., USDRUB or Brent trends) to modulate signal strength.
- Introduce a 'volatility term structure' check (e.g., 20-day vs 120-day Parkinson) to avoid regimes of rapidly expanding volatility which historically lead to drawdowns.

## Concrete changes from the parent
1. **Implemented a volatility term structure filter by comparing 20-day and 120-day Parkinson volatility; modulate signal strength when short-term volatility significantly exceeds long-term stability.** — This prevents entering positions during periods of sudden, regime-shifting volatility expansion, addressing the Martin recency and MDD issues by curbing tail risk.
2. **Increased decay window for residual momentum and volatility-adjusted signals from 120 to 180 bars, while softening the VWAP divergence influence.** — This increases persistence (autocorrelation) and reduces signal churning, directly mitigating the 147.7 annual turnover penalty and improving the overall fitness score.
3. **Added a macro-conditional trend filter using USDRUB, scaling the alpha contribution by the 20-day trend direction.** — This introduces regime-awareness, helping stabilize profits during changing macro environments as identified in the Martin ratio analysis.

