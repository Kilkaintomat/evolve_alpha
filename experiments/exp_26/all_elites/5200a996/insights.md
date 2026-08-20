# Factor `5200a996` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c7cab1c`; explore=`0556b894`; inspirations=`113e987d`, `1de9edd3`

## Why this mutation
This factor integrates microstructure flow (price-volume interaction) to reduce reliance on simple momentum while addressing the stability issues of a single-window RSI. By combining a price-volume correlation signal with a volatility-dampened price change component, the factor diversifies its mechanism and improves signal quality for the beta-neutral book.

## Insights used
- strategy_mutation
- volatility_scaling
- style_diversification

## Concrete changes from the parent
1. **Introduced a price-volume interaction term by calculating the rolling correlation between returns and traded volume.** — Price-volume correlation is a robust microstructure proxy that captures liquidity-informed trading. It acts as a non-momentum anomaly that helps differentiate the factor from existing style-crowded momentum signals.
2. **Implemented volatility normalization for the return component using a rolling 60-day standard deviation.** — Dividing the return signal by its volatility (Z-score style) prevents high-volatility assets from dominating the cross-section, which is essential for stable performance in a beta-neutral long-short book.

