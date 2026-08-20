# Factor `8a07adbf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c0574e5b`; explore=`0e908435`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
I addressed the high turnover and binary-signal failure modes by replacing brittle boolean logic with a smoothed, continuous Z-scored rank difference. By integrating overnight gap information and beta-residualization, the factor captures structural microstructure anomalies while remaining stable at the hourly scale.

## Insights used
- Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC. Reduce sensitivity by using smoothing (EMA or longer rolling windows) to decrease signal churn.
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- Incorporate overnight gap information (close_prev to open_curr) to complement the intraday price action. The current factors only use intra-day prices, missing the mean-reversion opportunity often found in daily openings.

## Concrete changes from the parent
1. **Implemented a continuous signal transformation using Z-scored rank differences instead of boolean logic.** — Boolean gates create discontinuous, high-turnover signals. Switching to a continuous Z-scored difference provides a stable gradient of expectations, reducing signal churn and improving the RankIC.
2. **Beta-neutralized the price returns by subtracting the lagged market return scaled by trailing beta.** — The original factor lacked market-residual properties. Neutralizing with REGBETA(ret, mkt_ret, 250) reduces exposure to market noise and targets stock-specific skill.
3. **Introduced an overnight gap component and increased rolling windows from 5-20 to 50-100 bars.** — Short windows cause noise-driven turnover. Using 50-100 bars stabilizes the factor, while the gap component captures the mean-reversion anomalies present in daily open-to-close transitions.

