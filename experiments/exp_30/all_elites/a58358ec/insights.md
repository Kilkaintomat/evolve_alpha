# Factor `a58358ec` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f51479c`; explore=`a7f41ecb`; inspirations=`66b503d3`, `891fe145`

## Why this mutation
I am introducing a robust volatility-scaling mechanism and extending the decay window to address high turnover, while incorporating a beta-neutralized reversal component to better capture idiosyncratic alpha. This approach balances the need for regime-adaptive signal scaling with structural stabilization to reduce churn and improve net performance.

## Insights used
- [turnover_optimization]
- [volatility_scaling]
- [beta_residual_alignment]

## Concrete changes from the parent
1. **Increased the smoothing decay window from 20 to 120 bars to significantly reduce signal churn and associated turnover costs.** — High annual turnover was the primary drag on fitness. A longer decay window enforces persistence, ensuring the signal captures meaningful trends while ignoring intraday noise.
2. **Replaced raw Parkinson volatility with a rank-normalized, capped version to ensure stable signal scaling across liquidity regimes.** — Uncapped volatility metrics can lead to extreme signal values during low-liquidity bars, causing the signal to blow up. Rank-normalization ensures a consistent distribution across the cross-section.
3. **Integrated beta-residualization for the reversal signal to focus on idiosyncratic price movements rather than market-correlated noise.** — Previous signals were too market-dependent. Removing beta exposure isolates stock-specific inefficiencies, which are more reliable for long-term alpha.

