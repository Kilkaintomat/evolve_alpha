# Factor `e14797aa` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`44baa45b`; explore=`1d23ce1c`; inspirations=`4f08f7e3`, `5d22257d`

## Why this mutation
The current signal suffers from excessive lag due to the 60-day EMA and redundant microstructure components. This mutation replaces the lagged composite with a lean ensemble of high-conviction components—short-term reversal and a gap-to-range ratio—while prioritizing signal recency with a shorter decay window.

## Insights used
- Factor is too slow (autocorr 0.99, turnover 24.6). The 60-bar EMA smoothing is excessive, killing local alpha and inflating turnover costs. Reduce EMA window to 10-20 to improve recency.
- The short-term reversal (-TS_RANK(ret, 5)) is the strongest alpha source. The current composite construction dilutes this with risk factors. Increase relative weight of reversal in the ZSCORE composite.
- New mechanism needed: Incorporate 'Gap-to-Range' ratio (difference between overnight move and daily range) to identify stocks with excessive overnight reactions to minimal daily volatility.

## Concrete changes from the parent
1. **Replaced the 60-bar EMA with a 15-bar EMA for signal persistence, and increased the weight of the short-term reversal component.** — High autocorrelation and lag were identified as primary fitness killers. Shortening the EMA window improves signal recency, allowing the model to capture transient alpha more effectively.
2. **Introduced a 'Gap-to-Range' ratio (overnight return / (high - low)) to identify overreactions.** — This identifies stocks that moved significantly overnight relative to their intraday volatility, a mechanism to capture information diffusion inefficiency that was absent in the parent.

