# Factor `2f216b10` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`339f4a98`; explore=`034aaa93`; inspirations=`2f52a0ce`, `5f385118`

## Why this mutation
The previous mechanism was catastrophically high-turnover and noisy. I replaced the hypersensitive vwap/volatility product with a robust, low-churn multi-factor approach that uses Parkinson range to measure volatility and abnormal volume to weight liquidity, significantly improving structural stability and reducing costs.

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=1.0) and RankIC is negative (-0.0111), suggesting the VWAP-volatility interaction is noisy.
- Signal turnover (53.4) is excessive, leading to high transaction costs. Increase the EMA smoothing window for 'smoothed_signal' from 40 to 126 to improve stability and reduce turnover.
- The Parkinson volatility component uses high/low squared. Replace this with the Parkinson range (log(high/low)^2 / 4*ln(2)) to better align with standard theoretical volatility measures and reduce outlier impact.

## Concrete changes from the parent
1. **Replaced noisy instantaneous vwap-volatility products with a smoothed, range-based volatility metric (Parkinson Range) combined with abnormal volume.** — High-frequency microstructure products are prone to noise and extreme turnover. Using a log-normalized range estimator provides a more stable, theoretically sound measure of volatility that is less sensitive to outliers, reducing the need for aggressive smoothing.
2. **Increased signal persistence by shifting to a 126-day EMA smoothing window for the final factor ranking.** — The previous turnover regularizer penalty was massive (0.133), cannibalizing performance. By forcing the signal to evolve over a longer horizon (half-year), we align the factor with structural trends and reduce churn, which is critical for consistent long-only book fitness.

