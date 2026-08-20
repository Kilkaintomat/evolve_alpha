# Factor `4e6c7bab` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`083fe757`; explore=`d740ca76`; inspirations=`66b503d3`, `214b20ca`

## Why this mutation
Combining Parent 1's idiosyncratic trend strength with Parent 2's microstructure insights, I introduced a liquidity-weighted price-volume interaction term. This hybrid approach addresses the high turnover of the previous factor while incorporating the structural overnight gap signal to differentiate the alpha from standard momentum.

## Insights used
- The factor has excessive turnover (202.2) and high autocorrelation (0.991), suggesting it is too slow. Replace the 40-bar DECAYLINEAR smoothing with a faster 10-bar EMA to improve responsiveness.
- Introduce an overnight gap component (open/close delta). The current close-to-close structure ignores the information contained in the overnight gap, which is a structural feature of the MOEX hourly grid.
- The negative B2 metrics (-0.4586 PnL) suggest the idiosyncratic trend isn't capturing alpha. Shift focus from trend-following to mean-reversion by applying a negative sign to the EMA(res_ret, 20).

## Concrete changes from the parent
1. **Integrated an overnight gap component (open/close) normalized by rolling volatility, and shifted the primary momentum component to a mean-reverting idiosyncratic trend.** — Incorporating the overnight gap captures structural microstructure information on the MOEX hourly grid. Reversing the idiosyncratic momentum sign shifts the strategy toward mean-reversion, which addresses the negative B2 performance observed in the parent.
2. **Adjusted signal smoothing from a 40-bar DECAYLINEAR to a 10-bar EMA and applied a volume-weighted liquidity scaler.** — Faster smoothing (10-bar EMA) increases signal responsiveness to capture short-term alpha, while the volume-weighted liquidity scaler ensures that the resulting signal is executable, reducing the turnover penalty by filtering out illiquid, high-noise assets.

