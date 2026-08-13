# Factor `d305f07f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`526c8d38`; explore=`e1cb71b4`; inspirations=`82651b54`, `829fa510`

## Why this mutation
This mutation preserves the structurally sound momentum and trend-consistency mechanisms while introducing a reactive liquidity-beta component and a volatility-sensitive regime filter to address the high turnover and drawdown persistence observed in the lineage. By refining the volatility dampeners and incorporating liquidity-beta, we aim to isolate robust idiosyncratic alpha from volatile noise.

## Insights used
- turnover_optimization: Signal turnover is 31.8, significantly reducing fitness via turnover_reg (0.079). Reduce the reliance on high-frequency components like overnight_gap to lower rank_autocorr.
- strategy_mutation: The combination of trend consistency and momentum is effective (low style_max_corr 0.08). Introduce a liquidity-beta component to further differentiate from pure momentum.
- parameter_tuning: Standardized ZSCORE dampening (std_adj) uses a 120-bar window. Evidence shows high MDD (0.511); consider shortening the window to capture regime-specific volatility spikes faster.

## Concrete changes from the parent
1. **Introduced a liquidity-beta component by calculating the cross-sectional correlation between liquidity shocks and market returns, then using it as a signal dampener.** — Adding a liquidity-beta dimension helps differentiate the alpha factor from generic momentum, lowering style_max_corr and improving the signal's structural durability during market stress.
2. **Shortened the volatility dampening window from 120 days to 60 days and applied a stricter ZSCORE clip.** — Faster adaptation to volatility spikes improves Martin_recency and reduces drawdown magnitude, allowing the factor to pivot away from high-volatility regimes more quickly than the previous 120-day window.
3. **Reduced the weight of the overnight gap component in the final signal synthesis.** — Lowering the contribution of high-turnover signals like overnight gaps directly addresses the high signal_turnover_ann and improves the RankICIR by reducing noisy microstructure spikes.

