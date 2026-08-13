# Factor `44418a7d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1be18579`; explore=`2fd8ad08`; inspirations=`19fc8e7b`, `4f692c89`

## Why this mutation
The existing factor is a style-congested momentum/liquidity clone (style_max_corr=0.987) with excessive signal lag. I am replacing the rigid Amihud*Parkinson product with a dynamic interaction between VWAP-to-price divergence and volume-price correlation to capture institutional execution pressure, while reducing the smoothing window to improve agility.

## Insights used
- [style_diversification][harmful][high]: The factor has a style_max_corr of 0.987, indicating it is a clone of existing momentum/liquidity styles despite the new mechanism. Mutation should significantly alter the signal's logic.
- [signal_smoothing][rigid][medium]: factor_autocorr_raw is 0.999, suggesting extreme persistence. While low-churn reduces costs, the 126-bar EMA likely causes excessive lag, leading to poor RankICIR. Reduce the EMA span to improve responsiveness.

## Concrete changes from the parent
1. **Replaced static proxy-based signals with a dynamic interaction between price-volume correlation and VWAP execution deviation.** — Moving from Amihud/Parkinson to VWAP execution pressure targets a more specific microstructure anomaly (institutional footprint), which reduces style correlation with simple momentum/liquidity benchmarks.
2. **Reduced temporal smoothing window from 126-bar EMA to a 20-bar decay-linear horizon.** — An overly persistent signal (autocorr=0.999) missed intraday and short-term alpha; the shorter, decay-based smoothing improves RankICIR by increasing responsiveness to price anomalies.

