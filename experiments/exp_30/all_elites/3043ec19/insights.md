# Factor `3043ec19` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`e01d99ff`; inspirations=`88afc093`, `cf3b6caa`

## Why this mutation
I am replacing the noisy turnover-based normalization with a more stable, risk-adjusted Amihud liquidity measure and introducing a volatility-scaled overnight gap interaction. This targets the turnover and RankIC decay issues while shifting the style towards structural liquidity risk, moving away from simple residual momentum.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [mechanism_diversification][rigid][medium]

## Concrete changes from the parent
1. **Replaced turnover-ratio liquidity normalization with an Amihud-inspired liquidity-risk measure (absolute return / value).** — The previous turnover-based denominator was too volatile, causing high rank noise. Amihud-style measures are more robust proxies for liquidity frictions and provide a better risk-adjustment for alpha signals.
2. **Introduced a volatility-scaled interaction term for the overnight gap component.** — Scaling the gap by trailing 252-bar volatility filters out lottery-like high-volatility stocks, preventing the factor from betting on noisy price movements that don't persist.

