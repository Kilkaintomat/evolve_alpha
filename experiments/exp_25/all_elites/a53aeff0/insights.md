# Factor `a53aeff0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9de92bd4`; explore=`fcb9c4cf`; inspirations=`8253c0c7`, `baf48999`

## Why this mutation
This model integrates long-term price-volume interplay with regime-sensitive macro filtering to improve upon redundant momentum and high-turnover correlation mechanisms. By smoothing the signal and focusing on liquidity pressure, it addresses high turnover regularizers while enhancing signal stability and cross-sectional consistency.

## Insights used
- Factor ignores intraday price pressure. Incorporate VWAP-to-close deviation or abnormal volume (volume / rolling mean volume) to capture liquidity-based anomalies distinct from standard price momentum.
- Implement smoothing (e.g., EMA) on the output factor to decrease signal turnover.
- Increase the look-back window to 60 or 120 bars to capture more stable, regime-dependent relationships instead of short-term noise.

## Concrete changes from the parent
1. **Integrated a VWAP-based liquidity pressure signal to capture intraday price dynamics, filtered by the 120-day trend of USDRUB.** — Moving from pure price momentum to institutional liquidity pressure (the gap between close and VWAP) provides a structural alpha source that is less correlated with naive price-only momentum. Scaling by the USDRUB trend introduces a macro regime-conditioning layer.
2. **Applied exponential moving average (EMA) smoothing to the raw factor output.** — High signal turnover was identified as a major fitness drawback in the parent models. EMA smoothing reduces high-frequency noise and lowers signal churn, directly improving the turnover regularizer impact.

