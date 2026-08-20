# Factor `d575d7b8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`268c61e7`; explore=`eaa1a380`; inspirations=`011484b2`, `1d57894b`

## Why this mutation
I am replacing the overly slow, static EMA smoothing with a more responsive 5-day window to address the rigidity insight. I am also incorporating an overnight gap component as suggested to better decompose price action and reduce style correlation.

## Insights used
- [parameter_tuning][rigid][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][medium]

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 20 to 5 bars to improve signal responsiveness.** — High factor autocorrelation (0.997) indicates the signal is too sluggish to capture fast-moving alpha; a faster EMA allows the factor to track microstructure changes more effectively.
2. **Incorporated an overnight gap component (open - prev_close) / prev_close into the signal construction.** — Overnight vs. intraday decomposition is a proven MOEX anomaly; this adds a new mechanism distinct from the existing price-displacement-to-volatility ratio.
3. **Removed the liquidity adjustment term (RANK(log_turnover)).** — The liquidity bias adjustment was contributing to style correlation without providing meaningful net fitness; removing it simplifies the mechanism and reduces alignment with canonical liquidity factors.

