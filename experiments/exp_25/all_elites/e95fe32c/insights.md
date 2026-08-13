# Factor `e95fe32c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`fbc06123`; explore=`c01f37c0`; inspirations=`98ee55d0`, `3e6f36fe`

## Why this mutation
I am hybridizing the structure to address the high-turnover/low-decay issue identified in the lineage. By replacing the overly aggressive EMA with a dual-window approach and introducing an Amihud-style liquid risk penalty, I aim to balance the responsiveness needed for alpha capture with the stability required for the Martin ratio.

## Insights used
- The signal has extremely low information horizon (ic_decay_horizon_raw=1.0). The 126-bar EMA smoothing is too aggressive, masking short-term alpha alpha signals. Reduce EMA window to 5-10 bars to capture faster alpha.
- The beta-neutralization using 250-day window is too slow for volatile MOEX regimes. The rank_ic is near zero (-0.0047). Switch to a faster 60-bar REGBETA to track rapid market-beta regime shifts.
- The liquidity-gate (t / TS_MEAN(t, 60)) is beneficial for coverage but doesn't capture microstructure risk. Introduce an Amihud liquidity proxy (abs(ret) / value) to better penalize illiquid, high-slippage names.

## Concrete changes from the parent
1. **Adjusted signal smoothing and beta-neutralization parameters to improve information capture; specifically reduced EMA window from 126 to 10 and REGBETA window from 250 to 60.** — The previous 126-bar smoothing was essentially nullifying the factor's information horizon. Reducing this allows the model to respond to alpha-generative events within a useful time-frame, while the faster beta-neutralization adapts better to rapid shifts in MOEX market regimes.
2. **Introduced an Amihud-style liquidity risk penalty; specifically added (abs(ret) / value) as a penalty term in the signal gating.** — Raw turnover alone doesn't account for the price impact of trading; names that move significantly on low volume (high Amihud) are risky to hold. This penalty suppresses these names, improving the robustness of the selection.

