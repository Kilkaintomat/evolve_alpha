# Factor `c29e2241` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0e39c4f6`; explore=`76236a91`; inspirations=`a0fe1db4`, `c3dd2a89`

## Why this mutation
I am introducing a cross-sectional volume-price correlation component to diversify the mechanism, as the current model relies too heavily on liquidity and residual returns. By combining this with a more responsive 30-day EMA and a robust log-turnover liquidity filter, I expect to improve recency-weighted metrics and reduce autocorrelation.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.965) and signal_turnover_ann (27.8) suggest excessive smoothing via 80-bar EMA; reduce EMA span to 20-40 to capture alpha faster and improve recency ICIR.
- [strategy_mutation][rigid][medium]: Style_max_corr (0.732) is high, indicating proximity to existing momentum/liquidity factors; incorporate cross-sectional volume-price correlation (e.g., CORR(ret, volume, 20)) to diversify the mechanism.
- [strategy_mutation][beneficial][medium]: Amihud proxy calculation (resid_ret.abs() / (value + 1e-6)) is dominated by low-volume days; use log-transformed turnover (LOG(turnover + 1e-9)) as a more robust liquidity measure.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 80 to 30 days to enhance signal responsiveness.** — High autocorrelation and excessive turnover were identified as bottlenecks; a shorter window allows the model to react faster to new regime shifts while maintaining sufficient persistence.
2. **Integrated a volume-price correlation signal to diversify the alpha mechanism.** — The current signal was too correlated with established momentum/liquidity factors; adding CORR(ret, volume, 20) provides an independent microstructure-based source of alpha.
3. **Replaced raw value-based Amihud liquidity with log-transformed turnover.** — Existing liquidity metrics were volatile due to low-volume days; log transformation stabilizes the input, making the cross-sectional ranking more robust.

