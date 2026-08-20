# Factor `e466e03f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b31f4a38`; explore=`b304dd98`; inspirations=`a5e18336`, `8c375afa`

## Why this mutation
The signal turnover is currently too high relative to its informational decay and autocorrelation, leading to excessive turnover costs. By switching to a volatility-scaled ZSCORE composite and incorporating a longer-term trend component (TS_RANK(close, 252)), we expect to stabilize the signal and improve the rank ICIR recency.

## Insights used
- The signal turnover (64.8) is too high relative to the autocorr (0.919), leading to an excessive turnover regularizer (0.162). Increase the DECAYLINEAR window from 20 to 60+ to stabilize rank turnover.
- The multiplicative interaction of flow and vwap_pressure creates high volatility in signal values. Replace the product with a ZSCORE-based cross-sectional combination to reduce impact of outliers.
- The IC decay horizon (29.2) is relatively low, suggesting the signal loses edge quickly. Incorporate a longer-term trend capture, such as TS_RANK(close, 252), to anchor the short-term pressure signal.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 20 to 60 to reduce rank turnover.** — Higher decay windows reduce daily signal churning, which directly lowers the turnover regularizer penalty and improves the beta-neutral book's net PnL by reducing transaction costs.
2. **Replaced multiplicative signal interaction with a ZSCORE-weighted summation.** — Multiplicative interactions amplify outliers; summing ZSCORED components enforces a more balanced influence of microstructure pressure and flow correlation.
3. **Integrated TS_RANK(close, 252) as a long-term trend component.** — Anchoring short-term microstructure signals with a long-term trend proxy improves the signal's information decay profile and stabilizes the ranking against transient daily volatility.

