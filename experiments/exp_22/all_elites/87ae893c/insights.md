# Factor `87ae893c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d0c8082d`; explore=`62f79f00`; inspirations=`ad3e213d`, `8549a8a1`

## Why this mutation
I am combining the microstructure-liquidity focus of the high-performing Parent 2 with a new intraday sentiment signal to improve RankIC and diversify away from style clones. By replacing the static lottery lookback with a relative measure and optimizing the smoothing windows, I address the turnover penalty and regime sensitivity identified in the insights.

## Insights used
- strategy_mutation[beneficial][high]: The factor captures little turnover alpha. Add an intraday component like (open - close) / close to exploit overnight-intraday reversals, which are distinct from the current daily microstructure signals.
- strategy_mutation[beneficial][medium]: The lottery penalty (TS_MAX(ret, 60)) is static. Modify to a relative range measure, such as TS_MAX(ret, 20) / TS_STD(ret, 60), to target regime-specific lottery-prone stocks more precisely.
- strategy_mutation[harmful][high]: The current factor is too slow (autocorr 0.998), leading to high signal turnover penalty. Reduce the final EMA(40) window to 10-20 to increase responsiveness and improve ICIR.

## Concrete changes from the parent
1. **Introduced an intraday reversal component as (open - close) / close to capture overnight sentiment.** — Overnight/intraday reversals are a distinct mechanism from the daily microstructure signals, helping to reduce correlation with existing style anchors.
2. **Replaced static lottery penalty with a relative volatility-adjusted range: TS_MAX(ret, 20) / TS_STD(ret, 60).** — This makes the penalty regime-dependent, targeting stocks that show lottery-seeking behavior relative to their own volatility history rather than just absolute returns.
3. **Reduced final EMA smoothing window from 40 to 20.** — Increasing responsiveness helps the factor capture regime changes faster, which improves ICIR and reduces the structural bias toward slow, high-autocorrelation signals.

