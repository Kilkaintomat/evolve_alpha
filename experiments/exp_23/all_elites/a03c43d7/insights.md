# Factor `a03c43d7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd11ea1a`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `8cfe231a`

## Why this mutation
This mutation preserves the high-performing momentum and microstructure components while introducing a liquidity-beta interaction and power-transform to amplify signal tails. By reducing the smoothing EMA window and incorporating cross-sectional liquidity-beta, we move away from crowded styles and improve signal response times.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a liquidity-beta interaction term using SIGNEDPOWER to amplify signal tails.** — Amplifying signal tails helps distinguish high-conviction alpha from noise, improving the RankICIR as observed in performance card lineage.
2. **Reduced the smoothing EMA window from 10 to 5 bars.** — Decreasing the window length reduces the lag in signal response, improving turnover efficiency and recency sensitivity.
3. **Integrated a liquidity-beta component to compute the correlation of stock turnover to market-wide turnover shocks.** — This mechanism diversifies the factor by capturing institutional liquidity dynamics, which are orthogonal to simple price momentum.

