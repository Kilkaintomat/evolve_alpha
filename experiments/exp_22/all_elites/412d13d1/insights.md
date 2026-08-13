# Factor `412d13d1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`61bac0fa`; explore=`06d3619c`; inspirations=`8c3a7f3d`, `df835657`

## Why this mutation
I am replacing the high-churn 5-day reversal component with a liquidity-aware microstructure signal (Close/VWAP deviation) and introducing a Brent-trend macro filter to improve beta-neutral stability. This hybridizes the structural trend-following mechanism with modern microstructure insights, aiming to reduce turnover (which penalized previous iterations) while maintaining strong RankIC.

## Insights used
- [strategy_mutation][harmful][high]: The current alpha combines slow momentum (IMAX) and fast reversal (DELTA). The high signal_turnover_ann (106.2) suggests the reversal component dominates churn. Reduce reversal weight to lower turnover.
- [mechanism_expansion][beneficial][high]: The alpha uses standard volatility normalization. Integrate Amihud liquidity or Corwin-Schultz spread to account for microstructure frictions, as the current book shows poor selection_pnl (-0.0446).
- [strategy_mutation][beneficial][medium]: Include a macro-conditioned tilt leveraging USDRUB or Brent trends, as the current residual-return performance is weak (b2_net_pnl -0.2193), suggesting market-neutrality is not well-captured.

## Concrete changes from the parent
1. **Replaced fast 5-day reversal with a liquidity-conditioned Close/VWAP deviation signal.** — The 5-day reversal caused high turnover and negative Sharpe; using Close/VWAP deviation captures intraday pressure more smoothly, reducing churn.
2. **Integrated Brent crude oil price trend as a regime-adaptive macro filter.** — Market-neutral performance (b2_net_pnl) was poor; conditioning stock rankings on the macro trend helps isolate idiosyncratic performance from market-level noise.

