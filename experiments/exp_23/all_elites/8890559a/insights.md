# Factor `8890559a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b93973d2`; explore=`0af1fd80`; inspirations=`1701fb4e`, `88b7a847`

## Why this mutation
This mutation targets the observed excessive signal turnover and poor beta-neutral performance by incorporating a beta-neutralized trend component and a Parkinson-range volatility filter. By replacing simple volatility proxies with the Parkinson range and adding a systematic beta-residualization to the trend quality measure, we improve the signal's information horizon and robustness against regime-driven market noise.

## Insights used
- The discrepancy between positive raw performance (net_pnl 1.02) and negative beta-neutral performance suggests this factor is primarily capturing directional market exposure.
- Experiment with shorter, faster windows (10-15 days) combined with a longer-term (60-90 days) mean-reversion filter to improve Martin ratio.
- Introduce the Parkinson range (high/low) to measure volatility instead of simple TS_STD of returns.

## Concrete changes from the parent
1. **Beta-residualize the trend persistence measure; specifically, compute the R-squared of the residualized return.** — Standard trend quality metrics (like RSQUARE_T) capture directional beta exposure in trending markets. Residualizing the return series before measuring trend persistence forces the signal to capture idiosyncratic price path consistency rather than market-driven momentum.
2. **Replace return standard deviation with Parkinson range (log(high/low)^2) for volatility normalization.** — The Parkinson range provides a more efficient estimator of price dispersion than return volatility, making it more robust against outliers and better at identifying low-dispersion 'quality' environments.
3. **Composite trend signal using multi-scale persistence (15-day and 60-day) with a liquidity-weighted rank filter.** — Combining a fast trend signal with a longer-term mean-reversion filter balances responsiveness to new information with structural stability, while ranking the liquidity proxy before use dampens the impact of extreme illiquid outliers.

