# Factor `ef3e12c2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05e81010`; explore=`6b616117`; inspirations=`d000a747`, `02254831`

## Why this mutation
The previous mechanism suffered from extreme turnover and low rank autocorrelation. By replacing rigid ZSCORE clipping with liquidity-weighted scaling and incorporating a multi-period trend decay, we balance persistence with responsiveness to improve the RankIC while mitigating excessive turnover costs.

## Insights used
- The signal has high turnover (273) and low rank autocorrelation (0.136), leading to high regularizer costs. Reduce trading frequency by using slower decay or longer-window moving averages to increase persistence.
- The model ignores liquidity. Introduce an Amihud-style liquidity factor (absolute return / value) to filter out names with high transaction costs, which currently penalize the book's net PnL.
- Introduce a faster signal component (e.g., 5-day return reversal) to improve IC decay horizon (currently 18.7 bars).

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted weighting mechanism using Amihud-style proxies.** — This filters for stocks where price impact is better justified by turnover, reducing execution slippage that penalizes PnL.
2. **Replaced rigid +/- 3 sigma clipping with a 5-day return-based reversal component.** — Adding a faster mean-reversion component improves the decay horizon and allows the signal to react to short-term noise, moving away from overly rigid normalization.

