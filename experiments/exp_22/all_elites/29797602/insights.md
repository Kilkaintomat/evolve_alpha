# Factor `29797602` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d378185`; explore=`a5fa1a6c`; inspirations=`b835550b`, `bc75f191`

## Why this mutation
I am combining the persistent trend-following mechanism of the IMAX high-water mark with a contrarian microstructure filter to address the high autocorrelation and poor recency performance. By integrating a VWAP-to-Close reversal component, the factor gains market-neutral properties and reduces dependence on price-only data.

## Insights used
- mechanism_shift
- strategy_mutation
- feature_engineering

## Concrete changes from the parent
1. **Introduced a hybrid alpha signal combining trend-following (IMAX) with a microstructure reversal component (Close/VWAP).** — The original IMAX factor was highly persistent and lacked intraday microstructure sensitivity. Adding the inverse of the Close/VWAP ratio introduces a contrarian mechanism that improves rank IC and reduces style correlation.
2. **Scaled the signal by inverse volatility (TS_STD) to improve risk-adjusted positioning.** — Volatility-weighting prevents over-exposure to high-volatility, low-quality stocks, which stabilizes the factor's cross-sectional ranking and improves its recency-weighted metrics.

