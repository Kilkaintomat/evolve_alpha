# Factor `f33cc73f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`be08b9aa`; explore=`ad7dcd5f`; inspirations=`513bb5ac`, `8f0f07cf`

## Why this mutation
This mutation targets the turnover penalty by replacing the volatile raw-signal weights with a rank-based ensemble blend and extending smoothing windows. By incorporating a Corwin-Schultz liquidity spread and normalizing volatility, the mechanism improves idiosyncratic alpha stability while reducing microstructure-driven noise.

## Insights used
- [strategy_mutation] (beneficial) (high): Introduce a liquidity anomaly mechanism using the Corwin-Schultz spread proxy (high/low ratios over 5 days) to complement volume trends, as current volume-based signals are prone to high turnover.
- [policy_bias_optimization] (fragile) (medium): The current raw_signal weights (0.7 trend, 0.3 vol) are arbitrary. Use an optimization-agnostic blend by ranking components independently and averaging them to reduce the impact of outliers in raw data.

## Concrete changes from the parent
1. **Replaced arbitrary weights with a rank-based ensemble blend for all composite signals.** — Weighted sums of raw signals are sensitive to extreme outliers in specific input series. Ranking components individually before averaging ensures that each signal contributes equally to the cross-sectional order, preventing one skewed series from dominating the ensemble.
2. **Integrated a 5-day Corwin-Schultz liquidity spread proxy as a liquidity-risk penalty.** — The original model relied heavily on volatility and volume trends. Adding a microstructure-based liquidity proxy helps filter out names with rapidly vanishing market depth, which typically exhibit high turnover and poor risk-adjusted returns.

