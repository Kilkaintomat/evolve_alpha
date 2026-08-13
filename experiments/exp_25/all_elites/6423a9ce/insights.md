# Factor `6423a9ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28608178`; explore=`ec384397`; inspirations=`1ef8871d`, `983cedba`

## Why this mutation
The current mechanism suffers from extreme turnover persistence (autocorr ~0.99) and low coverage, which hinders alpha capture. By integrating a Corwin-Schultz spread liquidity proxy and replacing binary macro logic with a continuous correlation-based regime indicator, we improve signal responsiveness and broaden the universe coverage.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_design

## Concrete changes from the parent
1. **Replaced the binary USDRUB-based regime filter with a continuous regime indicator based on the 60-bar rolling correlation between individual stock returns and USDRUB changes.** — Binary macro filters often result in sharp, noisy signals. A continuous correlation-based sensitivity measure allows the factor to smoothly scale its exposure to macro-regime shifts, improving robustness and reducing erratic signal flipping.
2. **Integrated a Corwin-Schultz spread estimate using daily High/Low ratios to proxy liquidity frictions.** — Direct liquidity estimation via High/Low price ranges is more microstructure-sensitive than volume-based Amihud proxies. This provides a cleaner signal for identifying stocks with hidden liquidity costs, improving the cross-sectional ranking alpha.
3. **Reduced the DECAYLINEAR smoothing window from 120 bars to 40 bars.** — Excessive smoothing was the primary driver of the 0.996 autocorrelation and stagnant performance. Reducing the window allows the factor to capture transient liquidity and regime shifts faster, balancing turnover costs with alpha decay.

