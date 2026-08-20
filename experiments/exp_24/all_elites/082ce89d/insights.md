# Factor `082ce89d` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`9739acdd`; explore=`941b0ff6`; inspirations=`387ab1af`, `86ac84e8`

## Why this mutation
I am synthesizing the high-performing momentum logic from Parent 1 with the liquidity-sensitive microstructure insights identified as beneficial. By replacing raw price momentum with a liquidity-adjusted, volatility-normalized cross-sectional signal, the factor reduces style overlap and improves adaptability to regime shifts.

## Insights used
- [strategy_mutation] (beneficial) (high): Incorporate liquidity-sensitive metrics like Amihud or turnover ratios to better filter for price impact, as style_max_corr is high (0.829).
- [strategy_mutation] (fragile) (medium): Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.
- [mechanism_mutation] (beneficial) (high): Explore microstructure signals like the Amihud illiquidity or Corwin-Schultz spread (using high/low prices).

## Concrete changes from the parent
1. **Replaced raw return-based momentum with a volatility-normalized Amihud-style illiquidity factor.** — Using the ratio of absolute returns to volume (Amihud) captures the price impact of liquidity, which is less crowded than standard momentum and provides a structural reason for return spreads. Volatility normalization (1/TS_STD) ensures the signal is not driven purely by high-risk, high-volatility names.
2. **Standardized the distribution using cross-sectional ZSCORE to improve portfolio construction rank-stability.** — Z-score normalization maps the signal into a stable distribution, ensuring that cross-sectional ranking is robust to outliers and providing better control over the portfolio's top-decile selection.

