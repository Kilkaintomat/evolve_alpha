# Factor `919ad5bf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`59ef498c`; explore=`29a6d99d`; inspirations=`d7fb19ef`, `1663a350`

## Why this mutation
The signal currently suffers from excessive autocorrelation and underutilized cross-sectional interactions. By replacing the static macro-filter with a dynamic interaction between liquidity impact (Amihud) and overnight gaps, and reducing the temporal smoothing to improve responsiveness, we aim to capture better short-term liquidity-driven mispricing while respecting the turnover penalty.

## Insights used
- The signal turnover is 40.6, far exceeding the 10x target. Excess turnover is cannibalizing the fitness score via the regularizer. Introduce stronger temporal smoothing or a more conservative entry trigger.
- Introduce a gap-response mechanism by using overnight returns (open/close[-1]) to differentiate from intraday momentum, as institutional rebalancing often happens at market open.
- Replace simple abnormal_vol with a signal using the Amihud liquidity ratio (abs_ret/value) to better capture true liquidity-constrained price impact.

## Concrete changes from the parent
1. **Introduced Amihud liquidity impact ratio (abs(ret)/value) to substitute abnormal volume.** — Amihud ratio provides a more robust, theory-grounded measure of price impact per unit of volume, which helps isolate institutional rebalancing from pure liquidity noise.
2. **Replaced static macro regime filter with an intraday-overnight return gap interaction.** — Overnight gaps are structural inefficiency points; interacting this with residual momentum allows the factor to catch mean-reversion following opening rebalancing.
3. **Reduced DECAYLINEAR window from 45 to 25 to improve signal responsiveness.** — High autocorrelation indicates the signal is too sluggish; a shorter decay window improves the RankIC by allowing the factor to adapt faster to changing market conditions.

