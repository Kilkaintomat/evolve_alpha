# Factor `7c893d23` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61bac0fa`; explore=`c91332cb`; inspirations=`06d3619c`, `22a1711b`

## Why this mutation
This model abandons simple price-trend momentum for a microstructure-based approach by combining volume-weighted returns with a liquidity-sensitive decay mechanism. By utilizing the 252-day residual return and Parkinson volatility, we anchor the factor in robust, lower-turnover signals while avoiding style-crowded momentum factors.

## Insights used
- The alpha is currently a direct clone of standard price-trend factors. Utilize the 'turnover' or 'value' inputs to create a volume-weighted return factor, which is less explored in the current archive.
- Introduce a liquidity-beta mechanism (e.g., correlation of stock returns with market-wide turnover shocks) to replace simple price-counting, as current momentum is prone to style-clone rejection.
- Factor displays high rank autocorrelation (0.907), indicating a slow, trend-following nature. Combine with a fast-mean-reverting component like VWAP-relative pricing to improve signal responsiveness and reduce style clustering.

## Concrete changes from the parent
1. **Implemented a volume-weighted residual return mechanism using 252-day beta-neutralization.** — Residualizing returns against market beta removes index-level exposure, while weighting by relative volume captures high-conviction idiosyncratic trends that are less likely to be style-clones of simple momentum.
2. **Incorporated a Parkinson range volatility denominator for dynamic risk-scaling.** — Parkinson volatility (high/low range) provides a more robust intraday volatility measure than daily close returns, allowing the model to dampen signals in hyper-volatile, noisy regimes.
3. **Added a VWAP-relative price component as a mean-reversion anchor.** — Comparing price to VWAP captures micro-structural exhaustion or overextension, adding a fast-moving element to the slow residual momentum component to improve signal responsiveness.

