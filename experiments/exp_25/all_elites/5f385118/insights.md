# Factor `5f385118` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b1dcc58a`; explore=`180d647e`; inspirations=`c1e6987e`, `539448df`

## Why this mutation
I am combining liquidity-based microstructure filtering (Amihud proxy) with volatility-normalized momentum to address the high-turnover and sign-instability issues identified in the parent programs. By introducing a decay-linear smoothing mechanism and replacing multiplicative macro-tilts with additive rank-conditioned components, I aim to stabilize the signal and reduce turnover costs.

## Insights used
- strategy_mutation
- threshold_tuning
- new_mechanism

## Concrete changes from the parent
1. **Integrated an Amihud liquidity proxy (abs(ret)/value) as a cross-sectional filter; specifically, I use the rolling 60-bar median of this ratio to normalize alpha candidates.** — This mechanism filters out illiquid spikes that contaminate price-based alphas, ensuring that only robust, liquid market movements drive the signal.
2. **Replaced multiplicative macro-conditioning with additive, rank-based components and applied a 45-bar DECAYLINEAR to smooth signals; specifically, I use a moderate 45-bar decay instead of the rejected 90-bar window.** — Additive rank-based integration avoids the sign-instability caused by multiplicative macro-correlation tilts, while the 45-bar decay strikes a balance between signal freshness and turnover regularizer maintenance.

