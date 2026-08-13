# Factor `40f9c22a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`be08b9aa`; explore=`5f1fd159`; inspirations=`d9f9c6ef`, `a56f92d2`

## Why this mutation
I am introducing a more stable liquidity measure and a longer decay window to combat high turnover and signal noise. By combining these structural changes with macro-conditioning, I expect to improve RankICIR while reducing signal turnover penalties.

## Insights used
- turnover_optimization
- volatility_dampener
- new_mechanism

## Concrete changes from the parent
1. **Switched from a 20-day to a 120-day EMA for the volatility dampener.** — The previous 20-day window was too sensitive to short-term noise; a 120-day window captures longer-term volatility regimes, leading to more stable weights.
2. **Replaced the daily turnover ratio with an Amihud illiquidity shock measure (ret.abs() / value).** — Amihud provides a more robust proxy for liquidity friction than simple turnover, effectively isolating idiosyncratic volume-price impact.
3. **Increased signal decay windows to 120 days for all components to enforce persistence.** — Longer decay windows stabilize ranks and lower excessive turnover, directly addressing the turnover penalty observed in the lineage.
4. **Incorporated a macro-conditioning trend layer using USDRUB changes.** — Conditioning momentum signals on USDRUB trends adds a regime-aware dimension to the alpha, improving independence from canonical style factors.

