# Factor `01d282c5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`598c0f6a`; explore=`3f116a6e`; inspirations=`a3f09a09`, `89e4b574`

## Why this mutation
I am shifting the factor towards a responsiveness-optimized microstructure signal by replaced the 250-bar rolling beta with a 60-day window, and replacing the institutional flow proxy with a volume-price trend divergence to address weak IC. These changes target the identified weaknesses in signal decay and institutional flow tracking while adhering to the diversity requirement.

## Insights used
- [strategy_mutation][beneficial][high]: The factor uses CORR(resid_ret, val, 30) which currently shows weak IC. Replace this institutional flow proxy with a volume-price divergence metric.
- [strategy_mutation][beneficial][high]: The resid_ret relies on a 250-bar rolling beta. This is too slow for volatile MOEX regimes. Switch to a 60-bar rolling window.
- [strategy_mutation][harmful][high]: The signal decay (40 bars) plus high autocorrelation (0.995) leads to excessive turnover regularizer costs (18.8 annual turnover). Reduce the smoothing decay.

## Concrete changes from the parent
1. **Shortened the market-beta estimation window from 250 to 60 bars to improve responsiveness to MOEX regime shifts.** — Long-term beta windows are often too rigid for rapidly evolving market regimes. A 60-bar window provides a better balance between idiosyncratic signal stability and adaptation to recent correlation structures.
2. **Replaced return-volume correlation with a volume-price divergence metric (correlation between return and turnover).** — Standard return-volume correlation often suffers from low signal-to-noise. Using turnover (volume/shares) relative to price trends provides a cleaner measure of liquidity-driven price movement.
3. **Reduced temporal smoothing from 40 to 20 days using DECAYLINEAR to lower signal turnover.** — Excessive smoothing leads to high lag, which impacts the ICIR and inflates turnover costs. A 20-day horizon is more suitable for capturing short-to-medium-term microstructure anomalies.

