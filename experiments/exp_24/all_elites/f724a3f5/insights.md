# Factor `f724a3f5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3368fac7`; explore=`64c39f67`; inspirations=`f0519a21`, `884b8c6a`

## Why this mutation
I am introducing a faster-decaying signal component by blending the existing sluggish structural alpha with a high-frequency microstructure signal based on price-VWAP divergence. This addresses the excessive 0.996 autocorrelation and 120-day smoothing lag identified in the lineage, while preserving the beneficial structural features.

## Insights used
- High factor_autocorr_raw (0.996) and signal_turnover_ann (11.7) imply extreme persistence. Mutation should introduce higher-frequency components or faster-decaying signals to improve signal agility.
- The 120-day EMA smoothing is excessive, contributing to sluggish rank drift. Reduce smoothing window to 30-60 days to better capture regime shifts.
- Current signal combines liquidity (Corwin-Schultz) and trend components. Introduce an 'abnormal turnover' component calculated as current turnover vs. 20-day mean to better capture institutional liquidity shocks.

## Concrete changes from the parent
1. **Reduced the global EMA smoothing window from 120 to 45 days and introduced a faster price-VWAP divergence signal.** — The previous 120-day window was too rigid, causing the signal to lag significantly behind market regimes. A 45-day window allows for better responsiveness while still maintaining enough persistence to be rank-stable.
2. **Integrated an 'abnormal turnover' feature, computed as the ratio of daily turnover to a 20-day rolling mean.** — Institutional liquidity shocks often precede price reversals or trend accelerations. Adding this feature allows the signal to capture regime-specific liquidity dynamics that are uncorrelated with the existing price-based structural features.

