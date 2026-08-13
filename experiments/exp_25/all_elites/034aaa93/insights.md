# Factor `034aaa93` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`160bad77`; explore=`0e58b71c`; inspirations=`31091869`, `9b5cb58a`

## Why this mutation
I am shifting the mechanism towards a trend-following microstructure factor that leverages the price-range volatility (Parkinson) to replace redundant gap components. By using non-linear signal interaction (signed power) and reducing the smoothing window, I aim to lower autocorrelation and capture higher-frequency reversal tendencies while maintaining turnover control.

## Insights used
- [strategy_mutation] (beneficial) (high): The signal has near-zero RankIC despite positive selection PnL. The components (VWAP, gap, liq_beta) are likely noisy or misaligned. Replace simple additive ZSCORE with non-linear interactions or volatility-scaled products.
- [signal_mechanism] (beneficial) (high): Current momentum-style gap (EMA(20)) and liq_beta (CORR 20) are redundant with existing momentum families. Introduce a price-range volatility or Parkinson range component to capture microstructure risk distinct from returns.
- [turnover_optimization] (rigid) (medium): Factor autocorrelation (0.997) is excessively high, leading to sub-optimal turnover (13.7). Reduce the 80-bar EMA smoothing window to allow faster response to liquidity shifts while maintaining stability.

## Concrete changes from the parent
1. **Replaced the simple additive ZSCORE signal fusion with a non-linear interaction using SIGNEDPOWER, and integrated a Parkinson-range volatility measure for microstructure characterization.** — Standard additive models often drown out strong signals with noise from redundant inputs; non-linear interactions help isolate structural relationships. Parkinson range captures volatility dynamics without the noise of daily return-based measures.
2. **Reduced the final smoothing window (EMA) from 80 bars to 40 bars to lower excessive signal lag.** — High autocorrelation (0.997) indicates the signal is too slow to react; 40 bars balances the need for low churn with the requirement to respond to meaningful market information transitions.

