# Factor `e51706ac` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fcb9c4cf`; explore=`ec3b8894`; inspirations=`8253c0c7`, `e4b30e2a`

## Why this mutation
The previous price-volume correlation and quantile-based momentum factors were brittle and style-correlated. This mechanism shifts to a microstructure-based alpha by calculating the log-ratio of daily turnover (liquidity) and its deviation from a long-term rolling mean, cross-sectionally adjusted to capture liquidity-driven reversals, which are more persistent than simple price momentum.

## Insights used
- [strategy_mutation][harmful][high]: The current price-volume correlation factor (10-bar) has a very short information horizon (ic_decay_horizon_raw=1.0) and high turnover. Shift mechanism toward longer-term structural price-volume patterns to reduce churn.
- [strategy_mutation][beneficial][high]: Factor signal_turnover_ann is 83.3, causing a turnover_reg of 0.208, which significantly hurts the fitness score. Implement smoothing (e.g., EMA) on the output factor to decrease signal turnover.
- [mechanism_design][neutral][high]: Existing logic fails to capture beta-residual returns (b2_net_pnl -0.47). Introduce macro-conditioning (e.g., USDRUB or Brent trends) to create a regime-aware factor that captures non-momentum alpha.

## Concrete changes from the parent
1. **Implemented a liquidity-shock factor based on deviation from 60-day turnover trends, smoothed with EMA.** — Moving from raw return correlations to liquidity-relative metrics reduces high-frequency noise and captures structural regime-aware alpha, which is less crowded than standard momentum.
2. **Integrated short-term USDRUB trend as a conditioning signal to cross-sectionally adjust liquidity shocks.** — Conditioning on macro variables like USDRUB helps differentiate the alpha in different market regimes, reducing correlation with pure style-based factors.

