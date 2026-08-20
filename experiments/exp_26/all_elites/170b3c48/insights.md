# Factor `170b3c48` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e57d9481`; explore=`3a45e369`; inspirations=`543d3c15`, `78946d69`

## Why this mutation
This evolution replaces the saturated price-rank mechanism with a multi-factor combination of liquidity-based microstructure (Amihud-style) and volume-weighted momentum. By using volume-price correlation and range-based volatility normalization, we target a lower style correlation and more robust risk-adjusted returns.

## Insights used
- The signal turnover (29.8) is significantly higher than the 10x target.
- Integrate volume data (e.g., turnover, VWAP residuals) as the current price-only factor is saturated.
- Add a new microstructure mechanism: daily return gap (open/close) vs overnight gap (close_t-1/open_t) to exploit mean reversion in short-term liquidity.

## Concrete changes from the parent
1. **Shifted to an additive multi-factor mechanism incorporating volume-price correlation and microstructure gaps.** — Moving away from simple price-level ranking to microstructure features reduces style crowding (high correlation to momentum) and diversifies the alpha signal source.
2. **Introduced volatility-adjusted abnormal turnover and liquidity interaction.** — Normalizing by range-based volatility and abnormal volume stabilizes the signal against outlier spikes, which historically improves Martin ratio and prevents excessive turnover.

