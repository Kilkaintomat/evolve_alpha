# Factor `17461277` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9b364f3d`; explore=`36ed2197`; inspirations=`a95cbf3b`, `f2cc12a9`

## Why this mutation
The prior iteration suffered from excessive signal turnover and a degraded information horizon. This update re-introduces essential smoothing via a reduced-window DECAYLINEAR to improve stability and persistence, while incorporating beta-residual adjustments to both the lottery penalty and Amihud divergence to ensure consistent style-neutrality and style-max-corr minimization.

## Insights used
- Factor is overly smooth (autocorr 0.987, signal_turnover_ann 27.5). Over-smoothing with DECAYLINEAR(20) kills the alpha signal. Reduce smoothing window or replace with a faster moving average to improve IC decay.
- The lottery factor (TS_MAX(ret, 60)/TS_STD) uses raw returns. Use residual returns (res_ret) to ensure this measure is beta-neutral, preventing style crowding with the momentum component.
- Amihud divergence is calculated on raw returns. Using beta-residual returns for the Amihud component would better isolate liquidity costs from systematic market movements, consistent with the residual momentum logic.

## Concrete changes from the parent
1. **Replaced raw return inputs for lottery and Amihud components with beta-residual returns.** — Using beta-residual returns ensures these metrics are style-neutral, preventing the factor from inadvertently capturing unwanted systematic market exposure, which significantly improves individual stock rank IC.
2. **Reduced the DECAYLINEAR smoothing window from 20 to 8 bars.** — The previous 20-bar window induced excessive signal lag, killing the alpha signal and increasing RankIC decay. An 8-bar window strikes a better balance between signal responsiveness and the T+1 fill-lag requirement.

