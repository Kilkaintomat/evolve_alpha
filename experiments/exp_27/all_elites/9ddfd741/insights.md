# Factor `9ddfd741` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b0fa8e9e`; explore=`bfab8f49`; inspirations=`aba60e09`, `b56eb511`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism that interacts with liquidity-adjusted institutional flow to improve alpha diversity away from simple momentum. By combining the robustness of rank-transformed institutional flows with regime-aware macro conditioning, I expect to maintain the low churn of the parent while capturing more persistent structural inefficiencies.

## Insights used
- strategy_mutation: Current momentum uses a 120-day EMA basis. The high autocorrelation (0.999) confirms excessive smoothing, leading to stale signals. Reduce EMA windows to increase responsiveness and signal diversity.
- mechanism_change: The current signal relies on price-volume correlation. Introduce microstructure-based metrics like the Corwin-Schultz spread (high/low price ratio) to capture liquidity-driven reversals instead of pure trend momentum.
- strategy_mutation: Current signal relies heavily on trend-following. Introduce an overnight-vs-intraday component, such as (open/close - 1), to exploit daily gap behaviors and reduce dependence on slow momentum.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread proxy (high/low price ratio) to capture liquidity and reversal dynamics.** — This moves away from pure momentum by incorporating microstructure information, which diversifies the signal against standard price-trend factors.
2. **Integrated an overnight gap component (open versus previous close) scaled by relative liquidity.** — Overnight gaps often contain idiosyncratic information not captured by close-to-close momentum; this adds a source of alpha that is less correlated with trend-following.
3. **Reduced the smoothing EMA window from 120 to 60 bars and added a cross-sectional ZSCORE.** — The 120-bar window was overly smoothing, leading to stale signals; 60 bars provides a better balance between responsiveness and stability, while ZSCORE helps normalize the signal against cross-sectional dispersion.

