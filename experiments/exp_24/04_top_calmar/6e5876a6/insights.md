# Factor `6e5876a6` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cad0125d`; explore=`8ac842dd`; inspirations=`0d6ac053`, `18c4f512`

## Why this mutation
I am combining the responsive microstructure signals from the Parent 1 lineage with the macro-regime filtering identified as underutilized in Parent 2. By reducing the signal decay to 120 days and introducing a dynamic VWAP-pressure component, I aim to improve factor reactivity and Martin ratio while maintaining the robust macro-trend conditioning proven in recent generations.

## Insights used
- Factor is overly smooth (autocorr 0.985) and underutilizes turnover budget. Reduce EMA window from 80 to 40-50 to increase factor responsiveness and improve recency-weighted RankICIR.
- The factor lacks microstructure signals related to price-volume divergence (e.g., OBV or VWAP-price ratio). Incorporate a VWAP-close differential to capture intraday pressure.
- The Parkinson volatility normalizer uses a simple rolling mean. Evidence from martin_recency (-3.436) suggests poor tail risk control. Switch to an exponential decay (EMA) for Parkinson vol dampening.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 80 to 50 bars.** — This increases signal responsiveness by allowing the factor to adapt faster to new information, addressing the low rank autocorrelation observed in slow-moving signals.
2. **Replaced simple rolling Parkinson vol dampener with exponential moving average (EMA) dampening.** — EMA provides smoother tail-risk control during regime shifts compared to a simple rolling mean, addressing poor Martin ratio performance.
3. **Integrated a VWAP-close divergence signal normalized by daily turnover.** — Adding a microstructure price-volume divergence captures intraday pressure and liquidity-constrained price movements, adding an independent alpha source.

