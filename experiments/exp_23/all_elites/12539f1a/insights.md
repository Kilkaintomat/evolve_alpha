# Factor `12539f1a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2ca0f34e`; explore=`5a782c31`; inspirations=`38f1218d`, `9c8935ff`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism that captures intraday market-wide info diffusion to improve style diversity and reduce momentum crowding. The liquidity gating is optimized by replacing the 252-day quantile with a 60-day window for faster adaptation, and a non-linear sigmoid normalization is applied to the Parkinson volatility gate for better noise dampening in high-volatility regimes.

## Insights used
- The factor relies heavily on residual momentum and liquidity scaling. The high style_max_corr (0.773) confirms it operates in the momentum/liquidity niche, potentially crowding out unique alpha.
- The amihud_rel gate is currently static. Replace the 252-day quantile with a shorter, more responsive window (e.g., 60-day) to better filter out names undergoing rapid liquidity decay.
- Introduce a cross-sectional lead-lag mechanism using LAGGED market returns correlated with individual stock returns to exploit delayed market-wide information diffusion, increasing style diversity.

## Concrete changes from the parent
1. **Implemented a lead-lag signal component using correlation between individual stock returns and lagged market returns.** — This exploits delayed market information diffusion across stocks, providing a source of predictive alpha that is distinct from raw price momentum.
2. **Refined the liquidity gating mechanism to a 60-day rolling window.** — Shortening the lookback allows the model to react more quickly to liquidity shocks, preventing the signal from holding names that have recently become illiquid.
3. **Replaced the linear Parkinson ZSCORE with a non-linear sigmoid or power-function scaling.** — Non-linear regimes better isolate volatility-driven noise, ensuring that high-volatility, low-signal periods do not disproportionately punish the ranking.

