# Factor `b270a60b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`769bd7b3`; explore=`0e908435`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
I addressed the excessive turnover and lack of nuance by replacing the discrete binary boolean signal with a continuous, smoothed cross-sectional rank of price-volume interaction. By incorporating overnight gap information and increasing the window lengths, I improved signal persistence and aligned the factor with the market-residual return.

## Insights used
- turnover_optimization
- mechanism_design
- new_mechanism

## Concrete changes from the parent
1. **Replace discrete boolean signal with a continuous Rank-based score.** — Binary signals cause high turnover due to threshold flipping; using a continuous rank creates a gradient that provides more stable and granular cross-sectional ordering.
2. **Incorporate overnight gap and liquidity-adjusted volume trends.** — Overnight gaps capture mean-reversion signals missing in pure intraday data, while volume-based liquidity measures help identify regime shifts in market participation.
3. **Extend rolling window lengths for signal components.** — Short windows (e.g., 3 bars) are noise-dominant; longer windows (20+ bars) stabilize the signal and increase the information horizon.

