# Factor `64f9e0b9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0e39c4f6`; explore=`76236a91`; inspirations=`a0fe1db4`, `e74ccd12`

## Why this mutation
Incorporating a volume-price correlation component helps diversify the mechanism away from pure momentum while maintaining structural independence, addressing the high style_max_corr constraint. Simultaneously, reducing the EMA smoothing span corrects the excessive signal lag identified as a harmful bottleneck.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.965) and signal_turnover_ann (27.8) suggest excessive smoothing via 80-bar EMA; reduce EMA span to 20-40 to capture alpha faster and improve recency ICIR.
- [strategy_mutation][rigid][medium]: Style_max_corr (0.732) is high, indicating proximity to existing momentum/liquidity factors; incorporate cross-sectional volume-price correlation (e.g., CORR(ret, volume, 20)) to diversify the mechanism.

## Concrete changes from the parent
1. **Reduced EMA smoothing span from 80 to 30 days to decrease signal lag and improve responsiveness to recent alpha.** — High signal turnover and autocorrelation in the parent indicated excessive smoothing was hindering performance; shortening the span allows the factor to adapt faster to new information.
2. **Integrated a 20-day cross-sectional price-volume correlation component into the alpha signal.** — Adding a volume-based correlation component differentiates the signal from pure momentum, leveraging established microstructure anomalies and helping lower style correlation scores.

