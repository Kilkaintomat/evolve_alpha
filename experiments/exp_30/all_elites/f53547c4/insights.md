# Factor `f53547c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cee72b8c`; explore=`0ab675f1`; inspirations=`82579af3`, `769bd7b3`

## Why this mutation
This factor combines a structural liquidity-based anomaly (Amihud) with price-volume interaction (VWAP-to-close deviation) to create a robust, persistent alpha signal. By incorporating a macro-conditioned component (USDRUB correlation) and applying a ZSCORE transform, the mechanism avoids the high-turnover noise of the parent while improving cross-sectional tail discrimination.

## Insights used
- The signal has extreme annual turnover (823.9), causing a heavy penalty (2.06). Use DECAYLINEAR or EMA instead of raw TS_MEAN differences to smooth the signal and reduce churn.
- The current signal turnover is excessive (851.7), causing a massive turnover penalty (2.129). The mechanism should shift from fast, erratic price/volume logic to slower, persistent signals like trend or liquidity.
- The current model uses a boolean cross-section (0/1), leading to poor tail information. Utilize ZSCORE or continuous ranking to allow the optimizer to distinguish between stocks better than a binary split.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned momentum factor using the Amihud liquidity measure and VWAP-to-close price deviation.** — Amihud captures structural liquidity shocks, while VWAP deviation measures intraday liquidity pressure. This combination provides a more stable, information-dense signal than simple volume or price-only metrics.
2. **Replaced binary boolean logic with a ZSCORE-normalized cross-sectional transformation.** — ZSCORE improves tail discrimination, allowing the book to effectively rank stocks instead of making an inefficient binary split, which reduces turnover and improves RankIC stability.
3. **Integrated a macro-conditioned tilt by calculating the rolling correlation of stock returns with the USDRUB exchange rate.** — This introduces a structural market-regime component, providing alpha that is persistent across cycles, unlike purely microstructure-based signals.

