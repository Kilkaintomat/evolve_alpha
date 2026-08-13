# Factor `e2cf6e5b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b7ab7713`; explore=`ad78ddf9`; inspirations=`64e2198e`, `16849486`

## Why this mutation
The previous implementation suffered from excessive turnover due to short-term mean reversion and additive signal noise. I have replaced the high-frequency components with a path-quality metric (volatility-adjusted trend strength) and implemented a regime-conscious weighting scheme to improve signal stability and reduce unnecessary churn.

## Insights used
- [strategy_mutation][harmful][high]: High turnover (76.7 vs 10 target) and low factor autocorrelation (0.92) indicate excessive churn.
- [strategy_mutation][beneficial][high]: The 'exhaustion' term is a TS_RANK of ret(5). This is saturated in the archive. Replace it with a Path Quality metric, such as TS_STD(ret) / TS_MEAN(ret), to capture volatility-adjusted trend strength.
- [strategy_mutation][beneficial][medium]: Information decay (ic_decay_horizon_raw=3.3) is too fast for the high turnover costs. Incorporate a macro-regime filter (e.g., USDRUB or brent trend) to suppress trading during high-noise, high-churn market periods.

## Concrete changes from the parent
1. **Replaced high-frequency reversal ('exhaustion') with a volatility-adjusted path quality metric (TS_STD/TS_MEAN).** — High-frequency reversal logic was contributing to excessive turnover and low IC decay horizons. Moving to a path-quality metric captures trend strength in a more stable, lower-turnover fashion, which is better suited for the long-holding-period requirement of the beta-neutral book.
2. **Introduced a macro-regime filter using USDRUB trend to scale the overall alpha intensity.** — Integrating exogenous macro data helps dampen signal generation during volatile regimes where simple microstructure signals often fail, thereby reducing churn and improving the Martin ratio by avoiding low-quality trading opportunities.

