# Factor `2758aa46` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a8c7b0de`; explore=`8d49ab97`; inspirations=`c1e1f625`, `55e4bfdf`

## Why this mutation
This mutation preserves the structurally sound sector-neutralized price momentum mechanism from the rare Parent 2, while addressing the excessive turnover and inconsistent performance noted in the insights. By replacing the brittle boolean rank-comparison with a continuous difference and introducing a volatility-scaling term and longer-window smoothing, we expect to stabilize the signal and improve its long-term ranking quality.

## Insights used
- The factor relies on raw return sums. The high turnover (122.6) and low ic_decay_horizon (2.9) suggest this is purely short-term noise. Replace return sums with liquidity-adjusted volume-price interaction dynamics.
- Current signal turnover is 154.4, resulting in a heavy 0.386 regularizer penalty. The factor is too volatile (autocorr 0.420). Increase smoothing window in TS_CORR or use DECAYLINEAR to lower churn.
- Changing to a continuous difference (t1 - t2) often improves RankIC stability and reduces noise in ranking orders.
- The martin_recency (-0.999) indicates poor consistency in profit delivery. Introduce a volatility-scaling term (e.g., divide by TS_STD) to stabilize the signal and improve the risk-adjusted execution.

## Concrete changes from the parent
1. **Transitioned from discrete boolean thresholding to a continuous difference based signal.** — Boolean markers in cross-sectional factors lead to abrupt ranking changes, causing high turnover. A continuous difference allows for more nuanced ranking and improves the stability of the IC.
2. **Introduced volatility scaling by dividing the core factor by the 22-day rolling standard deviation of returns.** — Volatility-adjusted signals tend to exhibit more consistent performance (improving Martin ratio) by preventing high-volatility, low-quality stocks from dominating the ranking.
3. **Extended the information horizon by shifting time-series operators from 3-day to 22-day windows.** — Shorter windows contribute to noise and high turnover. A 22-day window aligns better with the MOEX liquidity and the T+2 execution lag, capturing more persistent trends.

