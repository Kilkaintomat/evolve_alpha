# Factor `d943fb69` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d6dca84c`; explore=`9f790892`; inspirations=`8fefb0b8`, `fa22de3e`

## Why this mutation
The existing momentum-gap reversal mechanism suffers from high clone correlation (style_max_corr=0.896) and turnover issues. I am introducing a macro-conditioned regime-filter using USDRUB volatility and a path-quality filter (Trend R-squared) to differentiate the alpha from standard momentum, shifting focus to regime-sensitive capital flows.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [policy_bias][beneficial][low]

## Concrete changes from the parent
1. **Introduced a regime-filter by normalizing momentum signals by the 20-day trailing volatility of USDRUB.** — MOEX stocks are often highly sensitive to FX shocks. Scaling momentum by USDRUB volatility dampens signals during episodes of high macro-uncertainty, which historically improves the Martin ratio.
2. **Replaced simple momentum with a Trend-R-Squared weighted component.** — Filtering momentum by its linearity (Trend R^2) helps exclude noisy or mean-reverting price action, improving signal quality and potentially lowering style correlation with raw momentum clones.
3. **Increased smoothing windows from 20 to 60 days.** — Extending the window length reduces the frequency of signal reversals and lowers turnover, directly addressing the turnover cost drag identified in the metrics.

