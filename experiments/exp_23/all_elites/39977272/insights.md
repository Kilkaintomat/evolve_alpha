# Factor `39977272` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d887e8f7`; explore=`d7d27044`; inspirations=`ceae14c8`, `a32123a4`

## Why this mutation
The current mechanism is hampered by aggressive smoothing and high sensitivity to market-beta noise. By replacing the stale 252-day beta with a more responsive 60-day window and introducing an intraday gap signal to complement microstructure deviations, we balance responsiveness with structural stability.

## Insights used
- The residualization step (step 4) uses a 252-bar beta, which is likely outdated compared to the 60-bar EMA signal smoothing. Use a shorter REGBETA window to match the signal horizon.
- The 60-bar EMA smoothing is too aggressive, resulting in a high rank autocorrelation (0.910). Reduce the EMA window to ~20-30 bars to improve sensitivity and capture more alpha.
- The current mechanism is style-correlated (0.641). Incorporate intraday gap behavior (open/close ratio) to introduce a distinct information source beyond price-VWAP deviations.

## Concrete changes from the parent
1. **Reduced beta estimation window from 252 to 60 bars to align residualization with the primary signal smoothing horizon.** — Matching the beta estimation window to the signal horizon ensures the idiosyncratic component of the signal is filtered based on current market dynamics rather than long-term historical averages.
2. **Reduced EMA smoothing window from 60 to 30 bars and incorporated an overnight gap signal (Open/Close ratio).** — Lowering the smoothing window increases sensitivity to regime shifts, while the overnight gap adds a distinct alpha source to decorrelate the signal from pure VWAP-based microstructure anomalies.

