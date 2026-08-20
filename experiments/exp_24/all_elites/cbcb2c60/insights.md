# Factor `cbcb2c60` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`94989bd8`; explore=`3bf42b02`; inspirations=`e241f6ae`, `d7ec2147`

## Why this mutation
I introduced a 5-day lead-lag correlation mechanism to capture fast information diffusion and improved smoothing by replacing the high-churn TS_MEAN with a more robust DECAYLINEAR(120) window. These changes address the high signal turnover and slow information response observed in the lineage, balancing responsiveness with stable turnover.

## Insights used
- signal_turnover_ann is 15.4, exceeding the ideal 10x threshold. The DECAYLINEAR(90) window for smoothing is insufficient given the noisy underlying components. Increase smoothing window to 120-150.
- The lead-lag alpha using CORR(ret, mkt.shift(1), 20) is too slow. Shift to a shorter 5-day horizon to capture fast information diffusion, which better matches the T+1 execution fill.

## Concrete changes from the parent
1. **Increased signal smoothing horizon using longer DECAYLINEAR window.** — Increasing the DECAYLINEAR window from 90 to 120 bars effectively filters high-frequency noise and lowers signal churn, helping to bring annual turnover closer to the 10x target.
2. **Shortened the lead-lag correlation window to 5 days.** — Shortening the window from 20 to 5 days aligns the alpha signal with the fast-decaying nature of information diffusion in the MOEX market, capturing transient predictive edges that were previously smoothed away.

