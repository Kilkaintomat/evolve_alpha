# Factor `fd49bdfe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`beb40656`; explore=`b0f0d55b`; inspirations=`15b90b7b`, `f39c5d53`

## Why this mutation
I am strengthening the signal by integrating a conditional microstructure overlay while refining the regime-gating mechanics to address performance inconsistency. By replacing the static Parkinson-volatility dampener with an adaptive liquidity-trend condition, I aim to improve the Martin ratio and signal stability.

## Insights used
- strategy_mutation
- martin_recency
- threshold_tuning

## Concrete changes from the parent
1. **Replaced the static Parkinson regime damper with a conditional microstructure overlay; only penalizing spread-proxy when current Amihud liquidity is below its 60-day moving average.** — Static volatility dampening often suppresses signals in both healthy and stressed regimes indiscriminately. By conditioning on liquidity trends, the mechanism becomes adaptive to market-wide frictions, improving responsiveness to true microstructure costs.
2. **Swapped the final DECAYLINEAR(21) smoothing for a faster EMA(10) with an integrated cross-sectional lead-lag correlation term.** — Improving signal reaction time addresses the sluggish behavior identified in the raw autocorrelation while the added lead-lag term captures information diffusion between the market and individual stocks, enhancing RankIC.

