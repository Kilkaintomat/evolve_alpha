# Factor `9e71cb36` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`50713119`; explore=`45f1e0d9`; inspirations=`598c0f6a`, `4b507421`

## Why this mutation
The current factor suffers from high persistence (autocorr ~0.97) and relies on a static liquidity weight. I am introducing a relative turnover measure to capture abnormal liquidity shocks and reducing the smoothing window to improve turnover responsiveness, while replacing the raw volume-price interplay with a more robust microstructure-based anomaly.

## Insights used
- [strategy_mutation][beneficial][medium]: The liquidity weight log(v+1) is static. Replace with a relative turnover measure like turnover/TS_MEAN(turnover, 20) to focus on abnormal volume shocks rather than just size.
- [threshold_tuning][fragile][low]: The signal turnover of 47.1 is high. Combining ZSCORE(RANK()) with a slower decay or using rank-based transformations might reduce churn while maintaining the ICIR of 0.127.
- [strategy_mutation][neutral][high]: Use Corwin-Schultz spread estimates or Amihud illiquidity derived from high/low prices to identify liquidity-risk premia, which is a structural mechanism distinct from momentum.

## Concrete changes from the parent
1. **Replaced static log-volume weights with a relative turnover measure (turnover / rolling mean).** — Static volume weights often favor large-cap bias; relative turnover captures sudden information-driven liquidity shocks, which is more predictive of short-term price discovery.
2. **Integrated a Corwin-Schultz-style spread proxy (ln(high/low)^2) to refine microstructure signaling.** — This provides a cleaner signal of liquidity risk and intraday volatility compared to raw returns, helping to distance the factor from pure momentum clones.
3. **Adjusted decay window from 63 to 30 bars.** — Reducing the decay window helps improve the factor's adaptation to regime changes and lowers the autocorrelation of the rank signal, which should help lower turnover penalties.

