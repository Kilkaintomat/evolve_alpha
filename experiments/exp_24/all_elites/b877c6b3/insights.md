# Factor `b877c6b3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2cc9ca8e`; explore=`c9870845`; inspirations=`b3939a5e`, `cfbc2f8a`

## Why this mutation
The previous mechanism was a volatile, high-turnover price ratio prone to excessive costs. I reinvented the signal using a robust liquidity-adjusted price pressure metric combined with EMA smoothing to drastically reduce turnover and improve idiosyncratic alpha capture.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-turnover price ratios with a liquidity-aware price pressure signal using VWAP and volume normalization.** — Moving from raw price ratios to liquidity-adjusted pressure models (VWAP deviation) reduces microstructure noise and aligns the factor with liquidity-driven anomalies, which improves both net PnL and style independence.
2. **Implemented EMA smoothing (span=40) to enforce signal persistence and lower annual turnover.** — High turnover (269.6) was the primary fitness killer. Enforcing a longer-memory smoothing kernel ensures the signal doesn't flip daily, significantly reducing transaction costs in the long-only book.
3. **Integrated market-residual component via beta-adjustment.** — The previous signal failed to isolate idiosyncratic performance (negative b2_net_pnl). Subtracting the market's contribution forces the factor to focus on alpha, improving the beta-neutral book metrics.

