# Factor `e55cfabf` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`518b9a42`; explore=`7e1614de`; inspirations=`7163e5d4`, `cef95fbe`

## Why this mutation
The parent factor, while high in RankICIR, suffers from excessive signal turnover (249.4) and low autocorrelation (0.194). By extending the decay windows and replacing the noisy turnover-based liquidity filter with a more robust Amihud-based friction metric, we aim to stabilize the signal and reduce the turnover regularizer penalty.

## Insights used
- High signal turnover (249.4) severely penalizes fitness (turnover_reg: 0.624). Increase DECAYLINEAR windows for momentum (60) and vol_proxy (40) to 100+ to improve rank autocorrelation and reduce costs.
- Switch to using Amihud (abs(ret)/value) to filter based on price impact intensity.

## Concrete changes from the parent
1. **Extended smoothing windows for momentum and volatility signals, specifically increasing DECAYLINEAR windows from 40/60 to 125.** — Longer decay windows dampen transient market noise and high-frequency fluctuations, leading to higher rank autocorrelation and reduced signal turnover, directly lowering the turnover regularizer penalty.
2. **Replaced the RANK(turnover) liquidity filter with a more robust Amihud illiquidity proxy (abs(ret)/value).** — Amihud measures price impact per ruble traded, providing a structural view of microstructure friction rather than just volume quantity. This helps exclude names prone to high slippage, improving the quality of the long-only book.

