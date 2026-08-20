# Factor `b59a36b5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`82579af3`; inspirations=`f409f5c4`, `769bd7b3`

## Why this mutation
This mutation synthesizes liquidity-based microstructure anomalies with beta-neutralization to improve the RankIC while mitigating the high turnover and negative beta-neutral performance of the parent factors. By incorporating volume-weighted price deviations and overnight gap information, we create a more robust signal that captures stock-specific alpha rather than broad market beta.

## Insights used
- Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC. Reduce sensitivity by using smoothing (EMA or longer rolling windows) to decrease signal churn.
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- Introduce overnight gaps (open/close) into the signal calculation. The current mechanism only considers open-to-open returns. Using gap information can capture mean reversion more effectively than intraday volatility.

## Concrete changes from the parent
1. **Beta-neutralized return calculation using 250-bar rolling REGBETA to strip market exposure.** — Neutralizing market beta is essential to ensure the factor captures stock-specific alpha, improving the RankIC and b2_sharpe, as identified by the negative performance of un-neutralized beta-heavy signals.
2. **Incorporated an intraday liquidity-based anomaly: the difference between daily VWAP and close price, normalized by volatility.** — Replacing pure price-based signals with liquidity/microstructure metrics diversifies the factor away from momentum clones and directly addresses the need for intraday microstructure features.
3. **Added overnight gap return component (open vs previous close) and applied 60-bar EMA smoothing to reduce signal churn.** — Smoothing via EMA reduces turnover/regularizer costs, while overnight gap information provides a distinct, underutilized source of reversal signal.

