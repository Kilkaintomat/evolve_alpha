# Factor `158f9b64` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`2e3ab6af`; inspirations=`82579af3`, `0ab675f1`

## Why this mutation
I am combining liquidity-adjusted momentum with beta-neutralization to address the high turnover and poor beta-residual correlation observed in the parent programs. By replacing raw price volatility with volume-weighted price streaks and incorporating market-neutral filtering, I aim to improve both the decay horizon and the IC statistic.

## Insights used
- Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC. Reduce sensitivity by using smoothing (EMA or longer rolling windows) to decrease signal churn.
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- Introduce liquidity-adjusted features (e.g., Amihud or volume/turnover ratios) to capture microstructure effects which are currently ignored, potentially reducing style correlation (0.477).

## Concrete changes from the parent
1. **Implemented a beta-neutralized, liquidity-weighted momentum signal using a longer 60-bar EMA smoothing window.** — This reduces signal churn by replacing short-term volatile price deltas with a persistent trend measure while neutralizing market beta, which directly addresses the high turnover and poor beta-residual performance seen in the parents.
2. **Introduced liquidity weighting by scaling the return momentum by the inverse Amihud-style liquidity metric (Volume/Value).** — Weighting by liquidity ensures the signal focuses on stocks with higher tradeability and lower impact costs, which helps stabilize the ranking and reduces the turnover regularizer penalty.

