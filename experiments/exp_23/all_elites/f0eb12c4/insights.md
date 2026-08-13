# Factor `f0eb12c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd140a77`; explore=`12325c0d`; inspirations=`653ae519`, `6b06d350`

## Why this mutation
The factor suffers from conflicting turnover and signal decay objectives by mixing fast gap signals with slow momentum. I replaced the aggressive exponential Amihud gate with a smoother tanh-based signal flow and redirected the signal weighting to favor the lead-lag components that historically show higher stability and lower turnover costs.

## Insights used
- The factor has high autocorrelation (0.949) and high turnover (53.6). Combining slow momentum with fast intra-day gap signals creates conflicting turnover targets. Reduce gap signal weight to align with the slow momentum horizon.
- The lead-lag interaction (TS_CORR(resid_ret, mkt.shift(1), 60)) is a strong signal. Increase the weight of this lead-lag component while decreasing the contribution of the long_term_rev (252-day), which shows lower decay-adjusted performance.

## Concrete changes from the parent
1. **Replaced the binary exponential Amihud gate with a continuous sigmoid-based liquidity modulation.** — The exponential gate was too prone to discarding large swaths of the universe in high-volatility events, increasing turnover. A sigmoid function allows for a smoother transition, preserving coverage during market regime shifts.
2. **Increased the signal weight of the lead-lag component while pruning the long-term price-to-high reversal.** — Structural lead-lag signals demonstrate higher persistence in the current library; removing the long-term signal reduces the crowding of legacy momentum indicators and aligns with the 60-day horizon.

