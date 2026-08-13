# Factor `3db17860` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a9bdc3aa`; explore=`ca78de1a`; inspirations=`ccf2a15a`, `1daa1e2c`

## Why this mutation
I am combining the microstructure-based intraday price pressure (from parent 1) with an improved liquidity filter and an overnight gap component (from parent 2) to diversify the signal. To address the documented turnover and persistence issues, I am reducing the smoothing window and introducing volatility-scaling to the final composite.

## Insights used
- [strategy_mutation][harmful][high]: Factor displays extreme persistence (autocorr 0.991) and high turnover (26.0), causing excessive costs. Reduce smoothing windows (30 -> 10) to improve signal decay and responsiveness.
- [threshold_tuning][beneficial][high]: Negative rank_ic (-0.0044) and ic_tstat (-1.26) suggest the current logic (intraday price pressure + vol-corr) is consistently inverted. Flip the sign of the alpha construction (combined * -1).
- [mechanism_expansion][beneficial][medium]: Add a lead-lag component: correlate today's stock return with yesterday's market return (mkt_ret.shift(1)) to capture delayed responses in the liquid 50-stock universe.

## Concrete changes from the parent
1. **Flipped the overall signal sign and reduced smoothing windows.** — The negative rank_ic suggested the model was identifying underperformers but not trading them as such. Reducing smoothing from 30 to 10 days increases responsiveness, helping reduce the excessive persistence (autocorr 0.991) that drove turnover costs.
2. **Incorporated a market lead-lag component into the composite alpha.** — Integrating mkt_ret.shift(1) allows the factor to catch delayed regime reactions, building on the suggestion that liquid universes often exhibit cross-sectional delays, improving the signal's information decay property.

