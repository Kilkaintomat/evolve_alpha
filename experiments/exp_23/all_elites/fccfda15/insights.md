# Factor `fccfda15` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`286ad8c7`; explore=`595e7fa7`; inspirations=`bad3242a`, `f8f6e491`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism by regressing 5-day lagged returns against market moves, while simultaneously replacing the static 180-day momentum with a 20-day residual trend-reversal component to address style crowding. These changes incorporate target-specific microstructure and trend quality metrics to improve signal agility and reduce style correlation.

## Insights used
- [strategy_mutation][harmful][high]: Style correlation (0.757) is too high due to the dominant 180-day residual momentum component. Remove the 180-day DECAYLINEAR and replace it with a shorter-term (20-day) residual trend-reversal mechanism.
- [strategy_mutation][beneficial][medium]: Leverage cross-sectional lead-lag by incorporating a 5-day lagged return regressed against current market returns, capturing delayed institutional positioning which is currently absent from the signal mix.
- [policy_bias_optimization][fragile][medium]: The current alpha combines ZSCORE, RANK, and raw values. Map all components to RANK before combining to ensure cross-sectional stationarity and prevent one extreme outlier from dominating the rank order.

## Concrete changes from the parent
1. **Replaced long-horizon residual momentum with short-horizon residual trend-reversal (20-day).** — High style correlation was driven by the 180-day momentum; moving to a 20-day residual reversal mechanism targets short-term idiosyncratic mean reversion, which typically has lower correlation to broader momentum factors.
2. **Integrated a lead-lag predictive component using 5-day lagged returns regressed against market returns.** — This captures institutional delay in reacting to market shifts; regressing lag-returns against contemporaneous market moves extracts the systematic component of the lead-lag effect, providing a new alpha source.
3. **Standardized all signal components using cross-sectional RANK before final summation.** — Mixing raw, scaled, and ranked inputs leads to outlier dominance. Mapping all inputs to RANK ensures the signal is robust and stationary, allowing for more intuitive weight tuning.

