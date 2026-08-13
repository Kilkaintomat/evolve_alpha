# Factor `058503a7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c2d51213`; explore=`a85a3af2`; inspirations=`01b29d01`, `fbbe88a5`

## Why this mutation
I synthesized the microstructure-informed volume-price pressure logic from Parent 1 with liquidity-adjusted intraday-range normalization and beta-residualization insights from Parent 2. By replacing the indicator-based volume flow with a turnover-normalized VWAP-pressure metric and incorporating intraday return gaps, the signal captures cleaner microstructure inefficiencies while remaining robust to MOEX regime shifts.

## Insights used
- Replace the indicator function (v * sign(ret)) with a range-based vol metric like Parkinson volatility or relative high-low distance, which captures institutional 'footprints' without relying on raw volume spikes.
- Introduce overnight returns (open/close) into the calculation.
- Incorporate 'turnover / median(turnover, 60)' to penalize names with transient volume spikes that often distort simple flow-based factors, improving stability.
- Try using residualized returns (ret - beta * market_ret) to align with the fitness objective of beta-neutral book performance.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted VWAP pressure metric using turnover-normalization and relative intraday-range scaling.** — Normalizing flow metrics by 60-bar median turnover prevents transient volume spikes from dominating the signal, while range-based normalization scales the pressure by realized daily volatility, making the factor more stable across diverse market regimes.
2. **Incorporated a beta-residualized overnight gap term to capture microstructure-specific information distinct from daily momentum.** — Residualizing returns against market movements aligns the factor with the fitness objective of the beta-neutral book, and the overnight gap (open/close) provides an independent signal source from the intra-day VWAP-close pressure.

