# Factor `f308e0d1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6d3028d5`; explore=`ca807ebd`; inspirations=`8a49ffde`, `b1fd50d2`

## Why this mutation
I am introducing a combination of Corwin-Schultz microstructure spread estimation and an abnormal volume shock signal to enhance price-volume conviction. The DECAYLINEAR window will be reduced to 40 bars to balance responsiveness and churn, addressing the rigid smoothing issue.

## Insights used
- The 120-bar DECAYLINEAR smoothing is excessively aggressive, causing a 0.995 rank autocorrelation and high turnover costs. Reduce this window to 40-60 bars to improve signal reactivity.
- Factor decay is too aggressive (120-bar) relative to the 2-bar IC decay horizon. The signal vanishes immediately. Reduce DECAYLINEAR window to 10-20 bars for better sensitivity to incoming microstructure signals.
- Current signal relies on illiquidity (abs(ret)/value). Shift to a Corwin-Schultz spread measure using high/low prices to better estimate microstructure frictions.

## Concrete changes from the parent
1. **Replaced simple illiquidity ratio with a Corwin-Schultz spread estimator based on high/low log-ratios.** — Corwin-Schultz provides a more robust estimate of microstructure friction than simple return-over-value metrics; this improves rank ordering by filtering for liquid, low-cost assets.
2. **Reduced DECAYLINEAR smoothing window from 120 to 40 bars.** — The previous 120-bar window caused excessive signal persistence and high rank autocorrelation; 40 bars better aligns the signal decay with the observed information horizon.
3. **Added an abnormal volume shock component (current volume / 60-bar mean).** — Volume shocks capture institutional accumulation or distribution phases, introducing a dynamic liquidity-regime component that adapts faster than historical price-based momentum.

