# Factor `9982bb79` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`232e72b3`; explore=`2f11b1b9`; inspirations=`3f7be14a`, `41f17b6f`

## Why this mutation
The previous momentum-heavy approach was suffering from extreme style crowding and high turnover. By shifting to a microstructure-based mechanism using high-low price range (volatility) and volume-weighted turnover relative to the market, we move away from momentum-style correlation while targeting liquidity-based alpha.

## Insights used
- The current mechanism is a price-trend slope (Alpha158 variant). style_max_corr of 0.964 indicates extreme similarity to existing momentum factors. Mutation must switch to non-momentum primitives like volume/price interplay or microstructure.
- Introduce Amihud illiquidity or Corwin-Schultz spread estimates (using high/low) instead of simple close-price trends. These capture microstructure frictions that are less correlated with standard momentum price trends.

## Concrete changes from the parent
1. **Replaced momentum-based price slope with a microstructure alpha factor based on volume-weighted relative price range (high-low divided by volume).** — This replaces a high-correlation momentum signal with a microstructure-sensitive measure. By normalizing daily ranges by volume, we identify liquidity-constrained price discovery periods, which is a structural anomaly distinct from simple momentum.
2. **Incorporated a cross-sectional liquidity filter by neutralizing the alpha against the log-turnover of individual stocks.** — Liquidity-based signals can be biased by trading volume levels. Normalizing by log-turnover removes this volume-bias, ensuring the factor measures relative microstructure efficiency rather than just being a proxy for trading activity.

