# Factor `4f5bab79` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3dfb2767`; explore=`36fa4cd4`; inspirations=`b68c4a5a`, `ad4f8ad9`

## Why this mutation
I introduced volume-weighted price pressure and non-linear liquidity-pressure interactions to improve idiosyncratic alpha capture, while shortening the beta regression window to capture shorter-term beta fluctuations. These changes address the high signal turnover and poor beta-neutral performance identified in the insights, balancing structural alpha mechanisms with market-neutral rigor.

## Insights used
- The pressure signal (c - vwap) is a strong micro-structure indicator but currently lacks volume-weighting. Strategy: multiply pressure by log(volume) to prioritize high-conviction trades over low-liquidity noise.
- Introduce non-linear interaction by using TS_CORR(pressure, volume) to capture liquidity-pressure exhaustion regimes, which are structurally distinct from current momentum/reversal clones.
- Shorten the REGBETA window to 20 days to capture faster beta fluctuations.

## Concrete changes from the parent
1. **Integrated volume-weighting into the price-pressure mechanism and added a non-linear liquidity-pressure exhaustion component using TS_CORR.** — Volume-weighting filters out low-liquidity noise, while the TS_CORR interaction identifies when liquidity and price dynamics are diverging, signaling potential exhaustion. This increases signal robustness and independence.
2. **Reduced the beta regression window in REGBETA from 60 to 20 days.** — Shorter windows adapt more quickly to changing market environments and factor rotations, improving the accuracy of idiosyncratic residual returns.

