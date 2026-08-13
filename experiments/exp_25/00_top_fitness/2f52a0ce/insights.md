# Factor `2f52a0ce` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1d5052f5`; explore=`6788978b`; inspirations=`c3c2984d`, `d75ecbe2`

## Why this mutation
The previous signal suffered from low IC and high turnover regularizer impact. By replacing the simple VWAP deviation with a volatility-adjusted Amihud-style liquidity pressure and introducing a nonlinear regime-dependent sign-flip via USDRUB trend, we aim to filter out noise-heavy regimes and improve the directional predictive power (RankIC).

## Insights used
- The signal decay horizon is too short (1.0 bars) despite the 60-bar smoothing, indicating the information leaks quickly. Increase the smoothing window or introduce persistence via cumulative volume-weighted momentum.
- The factor currently misses intraday microstructure details. Incorporate Amihud liquidity or Corwin-Schultz spreads to condition the VWAP pressure signal on the cost of execution.
- The RankIC is near zero (-0.0031). The model captures regime-specific volatility but lacks directional predictive power. Explore combining VWAP pressure with relative strength to introduce a trending component.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity factor to condition the VWAP-price deviation.** — Liquidity-adjusted pressure signals are more robust than raw price-VWAP spreads because they penalize signals that occur in illiquid or high-impact environments. This helps distinguish between meaningful price discovery and random noise.
2. **Replaced linear macro-trend multiplication with a volatility-scaled regime regime-gate.** — Nonlinear regime-conditioning using volatility-adjusted trends prevents the factor from overreacting in stable regimes. This reduces unnecessary churn and keeps the ranking focused on periods of macro-driven price dislocation.

