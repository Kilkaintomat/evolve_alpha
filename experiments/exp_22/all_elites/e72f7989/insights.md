# Factor `e72f7989` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f7fd1e3a`; explore=`6ce92d29`; inspirations=`64a9f372`, `af52efe2`

## Why this mutation
This mutation targets the low Martin recency and high style correlation by introducing a liquidity-aware residual momentum mechanism. By replacing static trend components with a liquidity-shock ratio and volatility-adjusted residuals, the factor reduces reliance on crowded momentum styles while improving regime consistency.

## Insights used
- [style_diversification][harmful][high]
- [mechanism_mutation][beneficial][high]
- [microstructure_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an adaptive liquidity-shock ratio to dynamically weight the momentum signal.** — Replacing static trend components with a ratio of current turnover to 60-day median turnover adds an uncorrelated microstructure signal, reducing style correlation with plain momentum clones.
2. **Shifted to volatility-adjusted idiosyncratic residuals using a 60-day window.** — Replacing long-term 252-day trends with 60-day responsive beta-residuals aligns the factor's 'memory' with market microstructure dynamics, improving the Martin recency and regime robustness.

