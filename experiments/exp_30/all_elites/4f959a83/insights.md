# Factor `4f959a83` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`64c94fd4`; explore=`b3a86318`; inspirations=`88a25a35`, `ae5329f3`

## Why this mutation
The current signal suffers from high turnover and noise. By introducing beta-residualization to isolate alpha and incorporating an overnight gap signal, we improve signal quality and idiosyncratic skill. Smoothing via DECAYLINEAR balances the trade-off between information decay and the high turnover penalty.

## Insights used
- strategy_mutation[beneficial][high]: The factor ignores beta-residualization. Explicitly subtract beta * mkt_ret to focus on idiosyncratic stock alpha, improving the RankIC (currently 0.0425).
- strategy_mutation[beneficial][medium]: The factor fails to exploit overnight gaps. Incorporate (open - shift(close, 1)) / shift(close, 1) as a separate signal component to capture gap-fill dynamics.
- threshold_tuning[fragile][medium]: Rank autocorrelation (0.642) is too low, indicating excessive churn. Increase the effective window length or apply a DECAYLINEAR filter to stabilize positions and reduce trading costs.

## Concrete changes from the parent
1. **Implemented beta-residualization by subtracting trailing 250-bar beta-weighted market returns from the stock returns.** — Residualization removes market-beta exposure, allowing the factor to rank stocks by idiosyncratic performance, which increases the quality of the alpha signal.
2. **Added an overnight gap component (open/prev_close - 1) into the signal calculation.** — Overnight gaps capture unique microstructure and behavioral anomalies that intraday returns miss, diversifying the factor's information sources.
3. **Wrapped the final signal in a 60-bar DECAYLINEAR filter.** — Linear decay smoothing enforces persistence and reduces signal turnover, lowering the turnover regularizer penalty that currently harms fitness.

