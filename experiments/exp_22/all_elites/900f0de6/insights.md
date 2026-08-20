# Factor `900f0de6` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`05e6332a`; explore=`c09ca2de`; inspirations=`d7b8784c`, `8549a8a1`

## Why this mutation
This evolution combines the robust momentum-liquidity interaction from the explore-targeted lineage with a new volatility-of-volatility adjustment to enhance path consistency. By introducing a decay-based smoothing and a regime-dependent microstructure filter, I aim to stabilize the signal against the high turnover that plagued previous generations while improving the Martin ratio through volatility-adjusted risk weighting.

## Insights used
- High signal turnover (204.5) significantly penalizes fitness.
- The negative Martin ratio (-3.171) indicates inconsistent performance across time.
- Introduce a volatility-scaling mechanism (e.g., divide by 20-bar TS_STD) to switch from momentum to a volatility-adjusted momentum.

## Concrete changes from the parent
1. **Implemented a dual-layer risk control by scaling the signal with inverse 20-day volatility and applying a 40-day exponential decay to the ranking.** — High turnover was identified as a primary performance drain. Scaling by volatility (TS_STD) dampens noisy cross-sectional signals, while increasing the smoothing window (EMA from 20 to 40) explicitly optimizes for lower turnover regularizer penalties.
2. **Introduced a liquidity-conviction weight based on the ratio of volume to its 60-day trend.** — Previous models relied on simple rank differences which resulted in low recency ICIR. By weighting the momentum signal by abnormal volume (volume/TS_MEAN(volume, 60)), we prioritize high-conviction institutional moves over retail noise, improving the structural robustness of the signal.

