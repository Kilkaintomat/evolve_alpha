# Factor `1c31e96d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`64e7c772`; explore=`93ce58da`; inspirations=`4a9668af`, `86cd254a`

## Why this mutation
I am combining the structure of the high-performing range-based factor (Parent 1) with an adaptive macro-volatility adjustment and a turnover-reducing smoothing mechanism to mitigate the high costs identified in the lineage. By replacing the raw high-low range with a relative position indicator and adding a macro-volatility damper, I aim to improve the RankIC while making the turnover penalty more manageable.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- The martin_recency is -3.3, indicating poor drawdown management. Introduce a volatility-scaling component, such as dividing the signal by the trailing 20-day standard deviation of returns.
- The current alpha captures a short-term range-based anomaly. Complement this by adding a multiplicative term: the correlation between price and volume (using helper.CORR) over a 20-day window.

## Concrete changes from the parent
1. **Integrated adaptive volatility scaling by dividing the factor by a 20-day rolling standard deviation of returns.** — This anchors the signal to local volatility regimes, which helps manage drawdowns and improves the recency-weighted Martin ratio.
2. **Incorporated a 20-day price-volume correlation term to strengthen the signal-to-noise ratio in the cross-section.** — This acts as a secondary confirmation mechanism for the range-based alpha, capturing information about liquidity-driven price movements.
3. **Increased the smoothing window of the signal generator to 30 days and applied a final EMA smoothing.** — This stabilizes the signal ranking and effectively lowers the annual gross turnover, directly reducing the regularizer penalty.

