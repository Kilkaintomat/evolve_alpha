# Factor `d9f05949` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f03ae666`; explore=`a5dfa922`; inspirations=`ee1e5806`, `3cedd303`

## Why this mutation
The signal stability was compromised by excessive turnover from the execution component and weak regime filtering. I am replacing the RUONIA-based mask with a price-momentum-based regime filter and implementing a non-linear volume-price interaction term to improve alpha capture while lengthening the smoothing windows to stabilize turnover.

## Insights used
- [turnover_optimization][beneficial][medium]
- [new_mechanism][beneficial][medium]
- [policy_bias_optimization][harmful][high]

## Concrete changes from the parent
1. **Replaced the RUONIA-based regime mask with a price-momentum-based directional filter.** — Equity-specific alpha is better aligned with equity-price momentum than interest-rate trends; this should reduce the negative B2 Sharpe observed in the parent.
2. **Implemented a non-linear volume-price interaction term (VWAP - Close) * (Volume / ADV).** — Captures liquidity-driven mean reversion effects that were missing from the linear model, providing a more robust signal.
3. **Increased smoothing windows (DECAYLINEAR/EMA) to reduce turnover and align with information horizon.** — Current turnover is excessive; lengthening the decay periods forces the ranking to be more stable, helping to control the turnover regularization penalty.

