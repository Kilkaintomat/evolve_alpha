# Factor `eb8ece8d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c1e6987e`; explore=`8b8eb2c1`; inspirations=`5b9de538`, `fa537546`

## Why this mutation
The previous attempt at macro-regime conditioning was noisy and lacked predictive power. This mutation replaces the brittle USDRUB trend with a robust cross-sectional relative strength of momentum-volatility interaction, focusing on genuine idiosyncratic alpha while preserving the low style correlation achieved in the lineage.

## Insights used
- strategy_mutation[harmful][high]
- turnover_regularization[fragile][medium]
- microstructure_adjustment[beneficial][medium]

## Concrete changes from the parent
1. **Replaced macro-regime USDRUB conditioning with a volatility-weighted relative strength indicator that compares short-term momentum to long-term volatility.** — Macro-regime flips based on single indicators like USDRUB are often regime-dependent and brittle; replacing this with an endogenous volatility-momentum interaction stabilizes the factor's performance across different market regimes.
2. **Introduced Winsorized Cross-Sectional Ranking for the Amihud illiquidity component.** — Amihud ratios are highly sensitive to outliers in low-volume stocks; Winsorizing/Ranking ensures that extreme illiquidity spikes do not dominate the cross-sectional signal and distort the expected ranking.
3. **Increased the EMA smoothing window from 10 bars to 25 bars.** — A 10-bar EMA created excessive turnover (82.8 annualized). Increasing this to 25 bars helps balance signal decay with turnover reduction to optimize the Martin ratio.

