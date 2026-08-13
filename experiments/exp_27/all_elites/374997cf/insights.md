# Factor `374997cf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a0a303e`; explore=`372753ca`; inspirations=`afa901a8`, `a3c97a5c`

## Why this mutation
The original GTJA #122 suffered from excessive autocorrelation and style crowding by relying on triple-smoothed log-prices. I introduced a volume-weighted VWAP-price divergence mechanism to exploit microstructure frictions while incorporating volatility-scaling to address the drawdowns noted in the parent evaluation.

## Insights used
- Factor uses triple-smoothed log-price return, showing excessive autocorrelation (0.987). This leads to high turnover regularization and low sensitivity. Shift to higher-frequency price dynamics or volume-based signals to improve signal decay.
- The factor relies solely on close price. Incorporate 'value' (ruble turnover) or 'turnover' (ratio) to weight the price momentum, focusing on volume-confirmed moves which are more persistent in beta-neutral books.
- The factor is prone to deep drawdowns; introduce volatility-scaling (e.g., divide by TS_STD) to stabilize performance.

## Concrete changes from the parent
1. **Implemented a volume-weighted VWAP-price divergence metric instead of triple-smoothed log-prices.** — Moving from price momentum to volume-price interaction reduces correlation with canonical momentum styles while targeting microstructure-based liquidity anomalies.
2. **Integrated volatility-scaling using TS_STD to normalize the signal cross-sectionally.** — Scaling by volatility addresses the poor Martin recency metrics of the parents by dampening the impact of high-volatility, low-quality moves.

