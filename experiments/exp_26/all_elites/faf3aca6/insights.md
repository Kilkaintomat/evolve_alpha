# Factor `faf3aca6` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7f4d7f07`; explore=`3560185a`; inspirations=`54aa56bb`, `3311ee17`

## Why this mutation
I am combining the microstructure pressure signal with volume-weighted flow velocity and an overnight gap component to capture multi-scale alpha. Adaptive risk-scaling through relative Parkinson volatility ensures the strategy remains robust across different volatility regimes, while the updated DECAYLINEAR window balances signal responsiveness with turnover costs.

## Insights used
- turnover_optimization
- risk_scaling
- strategy_mutation

## Concrete changes from the parent
1. **Implemented relative Parkinson volatility scaling by normalizing current range against its 60-day mean.** — Static scaling proved too dampening; relative normalization allows the model to adjust risk sensitivity based on local volatility regimes, improving robustness during spikes.
2. **Integrated overnight gap (open-close) and volume-weighted flow velocity (price * volume / vwap).** — Diversifying information sources beyond simple price-VWAP divergence reduces dependency on a single microstructure anomaly and captures distinct investor behaviors.
3. **Shortened the DECAYLINEAR smoothing window from 60 to 10 bars.** — The high autocorr parent suffered from excessive persistence; shortening the window increases signal agility to capture faster alpha and lower the turnover penalty.

