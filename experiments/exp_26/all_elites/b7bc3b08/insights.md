# Factor `b7bc3b08` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5e94e363`; explore=`efd33ac7`; inspirations=`da075b88`, `c5487299`

## Why this mutation
The existing strategy relies on a rigid 60-day trend and overnight gap, which leads to high rank autocorrelation and style crowding. By introducing a volatility-normalized microstructure component and dynamic macro-regime conditioning (Brent oil trend), we add non-linearly to the momentum signal, aiming to improve the Martin ratio and reduce style correlation.

## Insights used
- The factor relies on a simple trend-gap summation (style_max_corr=0.771). The high rank_autocorr (0.998) indicates extreme stability; mutate by introducing non-linear interaction terms to reduce style correlation with simple momentum.
- The factor ignores overnight vs. intraday volatility. Incorporate the Parkinson range or high/low volatility metrics to penalize names with excessive intraday noise, improving the beta-neutral book's drawdown.
- The model lacks macro-regime conditioning. Integrate a beta to Brent oil or USDRUB changes to reflect the market-specific risk factors of the MOEX index.

## Concrete changes from the parent
1. **Integrated a macro-regime conditioning factor by scaling the core momentum signal with the 20-day trend of Brent oil prices.** — MOEX assets are highly sensitive to energy prices. Tying the alpha signal to the macro trend of Brent introduces regime-aware sensitivity, helping the model adapt to energy-led market phases.
2. **Added a volatility-normalized microstructure filter using the ratio of the overnight gap to the 20-day Parkinson range (High-Low volatility).** — This penalizes assets with high intraday noise relative to their overnight gap signal. Normalizing by the Parkinson range provides a more robust measure of 'clean' gap moves across different liquidity environments.

