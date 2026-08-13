# Factor `1a64eb2b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a9937ecd`; explore=`9739acdd`; inspirations=`387ab1af`, `cb295ab5`

## Why this mutation
I synthesized the momentum-based structure of Parent 1 with liquidity-sensitive microstructure signals and volatility-normalization to address the high turnover and poor drawdown consistency observed in the parent lineage. By replacing the noisy volatility std-dev component with an Amihud-style liquidity metric and introducing a beta-residualized mechanism, the model creates a more robust, style-diversified signal.

## Insights used
- [strategy_mutation][beneficial][high]: The beta-neutral book B2 underperforms (b2_sharpe: 0.068), suggesting the alpha is not orthogonal to the market. Residualize the entire factor against `mkt_ret` using REGBETA.
- [mechanism_design][beneficial][high]: The current logic mixes close prices and volatility, making the factor volatile. Replace the standard deviation component with a cross-sectional liquidity metric like turnover or Amihud ratio to capture structural frictions.
- [strategy_mutation][fragile][medium]: The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.

## Concrete changes from the parent
1. **Replaced high-noise volatility input with a liquidity-sensitive Amihud ratio proxy (absolute return divided by local volume).** — This reduces sensitivity to price-only noise and captures structural microstructure frictions that often predict return reversals better than raw volatility.
2. **Integrated market-residualization using REGBETA for beta-neutrality.** — Ensures the factor captures idiosyncratic returns rather than simple market beta, improving the alpha's orthogonality and Sharpe ratio.
3. **Added volatility-normalization by dividing the signal by a rolling standard deviation.** — This stabilizes the factor across different market regimes, helping to mitigate high drawdown episodes and improve the Martin ratio.

