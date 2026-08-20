# Factor `f6699279` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c0574e5b`; explore=`0e908435`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
This model integrates long-window trend stability to reduce the excessive turnover seen in Parent 2 and incorporates beta-neutralization to address the harmful sensitivity identified in Parent 1. By replacing binary boolean logic with continuous Z-scored liquidity-adjusted momentum, we expect to stabilize rank-order persistence.

## Insights used
- Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC. Reduce sensitivity by using smoothing (EMA or longer rolling windows) to decrease signal churn.
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- The boolean comparison (lhs < rhs) creates a binary factor which lacks cross-sectional nuance and contributes to the high turnover. Use ZSCORE or continuous RANK differences to provide a smooth gradient of expectations.

## Concrete changes from the parent
1. **Implemented beta-neutralization by subtracting the market-beta component from the asset returns.** — Beta-neutralization is essential for improving the quality of the long-short book and preventing market correlation from dominating the alpha. This stabilizes the net_pnl in beta-neutral regimes.
2. **Replaced binary boolean logic with a continuous liquidity-adjusted momentum score and applied Z-score normalization.** — Binary signals cause excessive turnover; continuous cross-sectional signals allow for more nuanced ranking and reduce the churn rate per bar, leading to lower turnover costs.
3. **Increased rolling window lengths for all time-series operations to 60-120 bars.** — Parent models suffered from short-term signal noise (e.g., 3-bar windows). Longer windows capture structural trends that persist beyond the execution lag, improving the information decay horizon.

