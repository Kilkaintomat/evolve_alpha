# Factor `56272745` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573d82a3`; explore=`200b6ff5`; inspirations=`487ad80f`, `492cdd08`

## Why this mutation
I am combining the robust residual momentum framework of the high-fitness parent with new microstructure insights (overnight/intraday gap decomposition) and a more stable, macro-conditioned volatility normalization. This balances proven long-term trend following with adaptive short-term microstructure signals to improve Martin recency and reduce turnover sensitivity.

## Insights used
- High turnover (196.9) significantly reduces fitness. Current signal components (trend, gap, amihud) drive excessive reshuffling. Shift to longer-window decay (e.g., 500d EMA) or rank-based smoothing to increase autocorrelation.
- The gap_signal (intraday reversal) creates noise due to high volatility. Replace gap - intraday with a multi-day (5-20d) overnight return drift to capture systematic behavior rather than microstructure noise.
- Style_max_corr of 0.767 indicates the factor is heavily reliant on existing momentum/reversal styles. Introduce a macro-conditioned tilt, such as correlation with USDRUB trends, to differentiate the mechanism.

## Concrete changes from the parent
1. **Replaced the high-turnover gap-intraday signal with a 20-day smoothed overnight drift signal.** — Microstructure noise from daily open-close gaps was inflating turnover. A multi-day overnight drift captures systematic news-arrival sentiment more stably, reducing unnecessary signal churn.
2. **Integrated an USDRUB-trend macro filter to adjust the residual momentum factor.** — By multiplying the momentum signal by the sign of the USDRUB trend, the mechanism becomes regime-aware, helping to reduce correlation with 'pure' equity style factors and boosting differentiation.
3. **Replaced simple volatility power scaling with a rank-normalized volatility ZSCORE.** — Power functions are overly sensitive to outliers. Z-scoring volatility provides a robust normalization that suppresses noisy, high-variance tickers without scaling bias.

