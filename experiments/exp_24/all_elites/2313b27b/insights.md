# Factor `2313b27b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`64e7c772`; explore=`e8af3053`; inspirations=`4a9668af`, `2cafb9e4`

## Why this mutation
I am combining the range-based price-volume interaction mechanism from Parent 1 with a robust volatility-scaling and relative intraday price positioning to improve drawdown management and signal quality. By slowing the turnover via an increased smoothing window and normalizing for market-wide liquidity, I expect to mitigate the turnover penalty while maintaining a distinct, non-cloned mechanism.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- Current fitness is dragged by high turnover. Incorporate market-wide liquidity shocks by dividing by median turnover over 60 bars or the IMOEX turnover to normalize the impact of traded volume.
- The martin_recency is -3.3, indicating poor drawdown management. Introduce a volatility-scaling component, such as dividing the signal by the trailing 20-day standard deviation of returns.

## Concrete changes from the parent
1. **Increased signal smoothing and normalized by relative intraday price position.** — Increasing the SMA window to 30 reduces signal churn, helping to avoid turnover costs, while using (close - low) / (high - low) aligns the signal with intraday mean-reversion patterns.
2. **Integrated market-wide volume normalization and volatility-based scaling.** — Normalizing the signal by trailing median volume reduces sensitivity to systematic liquidity shocks, and dividing by trailing return volatility improves risk-adjusted performance by penalizing high-volatility, low-quality moves.

