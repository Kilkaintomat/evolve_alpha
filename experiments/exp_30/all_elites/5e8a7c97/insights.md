# Factor `5e8a7c97` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`cee72b8c`; inspirations=`82579af3`, `0e908435`

## Why this mutation
I am combining price-volume liquidity interactions with a decay-based smoothing mechanism to address excessive turnover and improve beta-neutral performance. By incorporating VWAP-to-close deviations and smoothing the signal with DECAYLINEAR, the model gains structural persistence while reducing the turnover penalty.

## Insights used
- strategy_mutation [beneficial] [high]: Introduce a cross-sectional interaction by multiplying the volume differential with the Amihud liquidity measure
- turnover_optimization [fragile] [medium]: Apply a decay function (DECAYLINEAR) to the final output to retain more persistence
- strategy_mutation [harmful] [high]: The signal lacks beta-neutralization.

## Concrete changes from the parent
1. **Introduced a liquidity-weighted price-volume interaction factor, smoothing the output with a decay function.** — Combining volume differentials with price-based liquidity measures like VWAP-to-close deviation creates a more stable signal than volume-only metrics. Applying DECAYLINEAR directly mitigates excessive turnover, which was the primary driver of negative fitness in the parent.
2. **Beta-neutralized the return input by subtracting trailing market beta.** — The parent factor failed to capture stock-specific skill, resulting in poor beta-neutral book performance. Subtracting the market-residual component forces the factor to focus on idiosyncratic information.

