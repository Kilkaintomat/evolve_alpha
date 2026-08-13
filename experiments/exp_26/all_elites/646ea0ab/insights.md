# Factor `646ea0ab` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`113e987d`; explore=`1de9edd3`; inspirations=`5c7cab1c`, `499bf5d0`

## Why this mutation
The mutation abandons simple price-change momentum in favor of a microstructure-based liquidity signal (Amihud-style impact) combined with a volume-price pressure metric (VWAP deviation). This approach addresses library crowding by leveraging non-price momentum data fields while smoothing turnover through cross-sectional normalization.

## Insights used
- The current factor is a standard RSI-style momentum variant (style_max_corr=0.936). The mutation agent must abandon simple price-return ratios and implement an entirely different mechanism, such as price-volume interplay or liquidity-based anomalies.
- The factor uses raw close; it ignores volume. Incorporate 'turnover' or 'value' data to measure microstructure pressure (e.g., price vs. VWAP deviation), which provides a distinct mechanism from pure price momentum.
- The factor utilizes simple subtraction. Introduce rank-aware normalization via ZSCORE or SCALE to ensure better cross-sectional distribution and robustness against volatility outliers.

## Concrete changes from the parent
1. **Implemented a microstructure-based signal using the ratio of daily return to turnover, normalized cross-sectionally.** — This replaces raw price-trend signals with a liquidity-sensitive anomaly that captures price impact per unit of volume, providing a mechanism genuinely distinct from standard momentum.
2. **Incorporated cross-sectional ZSCORE to stabilize factor values.** — ZSCORE normalization ensures the signal is robust to volatility outliers and maintains a consistent ranking distribution, which improves the stability of the long-short book.

