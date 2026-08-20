# Factor `9678f328` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7d4c0ba1`; explore=`495e4c36`; inspirations=`9dad45b2`, `1e5a6eba`

## Why this mutation
I am addressing high turnover and lag by introducing a more adaptive, microstructure-informed liquidity gate using Corwin-Schultz spread, while rebalancing the momentum component to be more short-term responsive. This synthesis aims to improve signal persistence and Martin recency without increasing churn.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy as a liquidity filter to replace the simpler turnover-based gate.** — Corwin-Schultz provides a structurally grounded estimate of bid-ask friction, which improves signal quality by penalizing assets with high trading costs, directly addressing style-max-corr and IC decay issues.
2. **Shifted momentum decay window from 60 to 40 days and added a volatility-adjusted return penalty.** — Shortening the window captures recent residual momentum more effectively, while penalizing high-volatility, low-conviction regimes improves the beta-neutral book's stability and Martin recency.

