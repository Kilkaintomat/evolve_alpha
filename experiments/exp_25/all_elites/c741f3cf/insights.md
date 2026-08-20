# Factor `c741f3cf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62a17803`; explore=`c1e2d7ac`; inspirations=`2f52a0ce`, `f8f1f15c`

## Why this mutation
The current signal suffers from high turnover and noise-sensitive microstructure indicators. By integrating an overnight-gap component and applying ZSCORE-based cross-sectional normalization, we capture microstructure regime shifts while reducing signal churn via a longer 60-day smoothing window.

## Insights used
- [strategy_mutation] (beneficial) (high): High signal turnover (65.3) is heavily penalizing fitness (turnover_reg: 0.163). Mutation should increase DECAYLINEAR windows or add TS_MEAN to smooth signals for lower turnover and better rank autocorrelation.
- [strategy_mutation] (beneficial) (high): Explore 'overnight vs intraday' decomposition. The current signal uses raw close/vwap. Using open-to-close returns separately could capture different microstructure anomalies (e.g., overnight liquidity premiums).

## Concrete changes from the parent
1. **Decomposed price pressure into overnight and intraday components and applied ZSCORE normalization.** — Separating overnight gaps from intraday VWAP divergence captures distinct microstructure anomalies; applying ZSCORE ensures the signal is robust to cross-sectional scaling issues and outliers.
2. **Increased the DECAYLINEAR smoothing window from 20 to 60 days.** — This directly addresses the high turnover penalty by increasing the information horizon, forcing the factor to prioritize more persistent signals over transient price noise.

