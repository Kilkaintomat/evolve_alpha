# Factor `e174acd4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`55e4bfdf`; explore=`c2f7eaca`; inspirations=`61ee87e7`, `74e1c1d8`

## Why this mutation
The current model relies heavily on momentum-style components and exhibits high style correlation. By replacing the static macro component with a dynamic Brent-crude sensitivity factor and increasing the responsiveness of the reversal signal, we diversify the anomaly set and reduce style correlation.

## Insights used
- [strategy_mutation]rigid[high]: The macro_tilt (USDRUB correlation) contributes only 0.2 to the signal. Given the high style_max_corr (0.837), diversifying away from momentum/volatility by increasing macro-conditioned weight or adding oil-price sensitivity (Brent) is necessary.
- [strategy_mutation]beneficial[medium]: The short-term reversal (dist_to_min) is currently weighted at only 0.5. Given the high turnover regularizer penalty, increasing the weight of fast reversal might improve the RankIC without crashing the turnover.

## Concrete changes from the parent
1. **Replaced USDRUB macro-tilt with Brent crude oil price sensitivity, calculated via rolling correlation.** — Brent is a foundational driver for the Russian market and provides cleaner diversification than FX-rate sensitivity, which often conflates with general market beta.
2. **Increased the weight of the short-term reversal component (dist_to_min) and integrated a dampening factor based on rolling return volatility.** — Improving the signal contrast of the reversal component directly targets the RankICIR objective while keeping turnover controlled via the relative volatility dampener.

