# Factor `b7e40eb8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`88a25a35`; explore=`64c94fd4`; inspirations=`3d70a220`, `dc22626e`

## Why this mutation
I am combining the robust intraday/overnight decomposition from the successful parent with the liquidity-pressure mechanism (VWAP vs Close) suggested by recent insights. By replacing the high-churn simple mean-reversion with a beta-residualized, decay-smoothed intraday signal, I expect to drastically reduce turnover while improving idiosyncratic alpha alignment.

## Insights used
- strategy_mutation[beneficial][high]: The factor ignores beta-residualization. Explicitly subtract beta * mkt_ret to focus on idiosyncratic stock alpha, improving the RankIC (currently 0.0425).
- strategy_mutation[beneficial][medium]: The factor fails to exploit overnight gaps. Incorporate (open - shift(close, 1)) / shift(close, 1) as a separate signal component to capture gap-fill dynamics.
- new_mechanism[beneficial][medium]: Incorporate volume-price interplay by using the ratio of 'value' to 'volume' (VWAP) against 'close' to capture liquidity-based pressure.

## Concrete changes from the parent
1. **Implemented beta-residualization of stock returns using a rolling 250-bar OLS estimate.** — Residualizing returns removes market-level noise, directly addressing the low RankIC of the previous mechanism and focusing the alpha on idiosyncratic performance.
2. **Integrated an intraday liquidity-pressure component based on the Close/VWAP ratio combined with overnight gap returns.** — These components capture microstructure mean-reversion signals that are more stable and less prone to the high-churn behavior of simple price-mean ratios.
3. **Applied DECAYLINEAR(60) for signal smoothing to stabilize positions.** — High turnover metrics in previous iterations were driven by noisy raw signals; long-memory smoothing significantly reduces trading frequency and turnover regularizer costs.

