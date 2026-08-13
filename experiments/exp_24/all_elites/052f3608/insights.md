# Factor `052f3608` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`199b06df`; explore=`1b982cbd`; inspirations=`62849368`, `f7af19a5`

## Why this mutation
I am introducing a hybrid mechanism: combining abnormal volume (market microstructure friction) with a beta-residualized momentum decay. This addresses the high style correlation and drawdown management issues by ensuring the signal is both volatility-normalized and market-neutral, reducing turnover through a longer EMA window.

## Insights used
- style_diversification
- turnover_optimization
- mechanism_mutation

## Concrete changes from the parent
1. **Integrated an 'abnormal volume' component defined as volume divided by its 60-day SMA to capture liquidity-based pressure.** — Abnormal volume acts as a proxy for information flow and liquidity impact, providing a structural alpha component that is independent of simple price-range oscillators, helping reduce style correlation.
2. **Implemented volatility normalization for the signal using a 21-day TS_STD, and applied a 60-day EMA for smoothing.** — Volatility normalization stabilizes the cross-sectional ranking across different market regimes, while the 60-day EMA significantly reduces signal churn, lowering the turnover penalty.
3. **Beta-residualized the final signal using REGBETA against market returns with a 250-day window.** — Removing beta-exposure ensures the ranking reflects stock-specific skill rather than market-driven momentum, which directly improves the beta-neutral book performance (b2_net_pnl).

