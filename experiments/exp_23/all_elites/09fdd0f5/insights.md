# Factor `09fdd0f5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`59ea35d9`; explore=`d1e10707`; inspirations=`7d7e9a87`, `95bd2e96`

## Why this mutation
The original momentum factor (close - shift(20)) was redundant and high-turnover. I replaced it with a liquidity-validated, volatility-adjusted price momentum metric that incorporates volume-weighted price trends and Parkinson range filtering to improve signal persistence and reduce noise-driven churn.

## Insights used
- The factor ignores volume data. Shift towards volume-price interplay; for instance, use (close - SHIFT(close, 20)) / volume or volume-weighted momentum to capture liquidity-validated price trends.
- Factor is raw price change. Introduce path quality metrics like TS_STD or Parkinson's range to reward trends with lower volatility, penalizing high-volatility price spikes.
- Current mechanism is a simple 20-day momentum (close-shift(20)). The high style_max_corr (0.89) indicates it is redundant with existing library momentum factors.

## Concrete changes from the parent
1. **Replaced simple price momentum with a liquidity-validated volume-price trend metric; specifically (close - shift(20)) / (volume / median_vol).** — Normalizing momentum by volume ensures that the price movement is validated by buying pressure, which increases signal robustness and reduces noise.
2. **Introduced a volatility filter using the Parkinson Range (high/low volatility) to dampen signals during high-volatility, low-reliability periods.** — By incorporating path-quality metrics like the Parkinson range, we favor trends with lower volatility, improving the risk-adjusted return and reducing signal churn.

