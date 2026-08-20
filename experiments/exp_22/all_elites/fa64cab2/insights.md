# Factor `fa64cab2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`90e9050d`; explore=`e6a2a78b`; inspirations=`b835550b`, `f2e7b58b`

## Why this mutation
I am addressing the high turnover and noise issues identified in the parent by implementing a more robust Corwin-Schultz microstructure spread estimation (20-day median instead of 5-day max) and smoothing the volume component using a log-normal Z-score normalization. These changes stabilize the signal, prioritize persistent microstructure frictions over transient noise, and reduce the signal churn.

## Insights used
- Current signal turnover is high (102.8), causing high turnover penalty. Increase EMA smoothing window from 5 to 20 to reduce signal churn and improve RankICIR.
- The Corwin-Schultz spread proxy uses a 5-day max, which is extremely noisy. Replace with a 20-day median to stabilize microstructure friction estimation.
- The abnormal volume component relies on a simple EMA(20) ratio. Replace with a Z-score of log-volume to normalize shocks across liquid and illiquid stocks.

## Concrete changes from the parent
1. **Replaced the volatile peak-based Corwin-Schultz spread with a median-based robust estimator; specifically changed the window from a 5-day max to a 20-day median.** — High/low ranges are prone to outliers. Using a 20-day median provides a more stable estimate of structural liquidity friction, which should lower the turnover penalty and improve signal persistence.
2. **Replaced simple volume ratios with cross-sectional Z-score of log-volume; specifically applied ZSCORE(LOG(v + 1e-6)) and compared it against a rolling mean.** — Raw volume ratios are heavily skewed by stock-specific liquidity profiles. Log-transformation and cross-sectional normalization allow for a consistent definition of 'abnormal' volume across the entire universe, improving signal robustness.
3. **Increased signal integration smoothing to reduce churn; specifically increased the final EMA window from 5 to 20.** — The previous window was too short, capturing high-frequency noise that resulted in high turnover costs. A 20-day window aligns better with the target information horizon and improves the RankICIR.

