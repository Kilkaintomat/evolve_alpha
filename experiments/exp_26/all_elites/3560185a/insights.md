# Factor `3560185a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`99f1e5af`; explore=`1d23ce1c`; inspirations=`4f08f7e3`, `5d22257d`

## Why this mutation
The previous mechanism suffered from extreme smoothing and high signal turnover, diluting alpha. I have implemented a multi-factor signal using decay-weighted price-volume conviction and a dynamic volatility-scaled regime filter to improve responsiveness and risk-adjusted returns.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][beneficial][medium]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Implemented a volume-weighted reversal component using TS_CORR(ret, value, 60) to identify institutional conviction.** — Replacing a simple return-based reversal with a volume-price correlation signal captures institutional flow persistence rather than just mean reversion, which historically improves rank_ic.
2. **Introduced a dynamic volatility-scaling factor using 20-day Parkinson range (log(high/low)).** — Scaling by volatility normalizes signal quality across different market regimes, preventing noisy high-range days from dominating the factor.
3. **Reduced EMA smoothing from 60 to 20 days and introduced DECAYLINEAR for signal processing.** — The 60-day EMA was causing significant lag and autocorrelation issues; a shorter, decay-weighted window improves the information horizon and recency-weighted metrics.

