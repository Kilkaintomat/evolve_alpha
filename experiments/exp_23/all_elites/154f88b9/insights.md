# Factor `154f88b9` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`9356c710`; explore=`65992e8d`; inspirations=`1a05e225`, `d0474f9f`

## Why this mutation
The parent strategy is highly effective but plagued by excessive turnover and high factor autocorrelation. By introducing a Corwin-Schultz spread proxy to capture structural microstructure frictions and applying deeper decay smoothing, we aim to stabilize the ranking and reduce churn while preserving the strong RankICIR.

## Insights used
- Factor autocorrelation of 0.993 is too high, leading to signal_turnover_ann of 19.0.
- Replace with Corwin-Schultz spread estimator derived from daily high/low to capture microstructure frictions, providing a structural reason to persist compared to momentum.
- Current signal relies heavily on 60-day residual momentum (rank_ic=0.0347), which is a saturated category.

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread estimator as an additional liquidity-friction feature to diversify away from pure momentum.** — Corwin-Schultz estimates the bid-ask spread from high/low ratios, providing a structural alpha source linked to microstructure frictions rather than price trends, which helps lower style correlation.
2. **Adjusted DECAYLINEAR smoothing window to 40 days and applied it to the combined signal.** — The original factor was too slow (autocorr 0.99) but also sensitive to noise. Increasing the decay window aligns the information horizon with the market's structural persistence while smoothing out transient microstructure noise.

