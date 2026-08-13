# Factor `59ea35d9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9e3f0d53`; explore=`baec2f44`; inspirations=`59f63c06`, `8e5c9d38`

## Why this mutation
This mutation pivots away from the high-churn, price-only momentum of Parent 1 and 2, instead constructing a robust, liquidity-aware factor that uses price-volume divergence and intraday gap characteristics. By incorporating a smoothing EMA and macro-conditioned volatility normalization, the factor reduces turnover costs while capturing structural microstructure anomalies that are style-neutral.

## Insights used
- Current RSV30 is highly correlated (0.932 style_max_corr) to existing momentum factors. Shift focus from price levels to volume-price divergence, such as the correlation between returns and turnover.
- Current factor_autocorr_raw (0.893) is too high, leading to excessive turnover costs (84.8 ann turnover). Introduce a smoothing EMA or DECAYLINEAR to improve persistence and reduce churn.
- The current signal uses only high/low/close. Incorporate 'intraday gap' (open/close of previous day) as a separate signal component to capture overnight information leakage, independent of current channel-based rankings.

## Concrete changes from the parent
1. **Implemented a volume-weighted price-divergence metric combined with an intraday gap, smoothed via a decaying EMA.** — By combining volume-pressure (close vs vwap) with the overnight gap, we move from simple channel-positioning to capturing microstructure information leakage, effectively lowering style-correlation with standard momentum.
2. **Applied dynamic smoothing using DECAYLINEAR to the final signal series.** — This reduces signal chatter (turnover regularizer penalty) and improves rank IC persistence, addressing the high factor_autocorr_raw observed in parent candidates.

