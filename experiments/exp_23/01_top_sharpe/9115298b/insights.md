# Factor `9115298b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd606ac9`; explore=`80a912da`; inspirations=`e5cf3ba2`, `0add1636`

## Why this mutation
The core signal is overly smoothed, causing high autocorrelation and poor recency performance. By reducing the smoothing window (EMA from 20 to 10) and introducing a cross-sectional lead-lag macro interaction with USDRUB, we increase signal sensitivity and diversify alpha sources beyond residual momentum.

## Insights used
- The high factor_autocorr_raw (0.983) and low signal_turnover_ann (34.1) indicate very slow signals. The model relies heavily on momentum and mean-reversion with intense smoothing. Shift towards microstructure-based alpha.
- Style correlation 0.607 suggests heavy reliance on residual momentum components. Incorporate a new mechanism like cross-sectional lead-lag relative to USDRUB or Brent trends to diversify alpha sources.
- EMA(..., 20) in final smoothing creates high autocorrelation. Test shorter windows (5-10) to improve signal sensitivity while monitoring turnover impact via the regularizer.

## Concrete changes from the parent
1. **Reduced final signal smoothing window from 20 to 10 periods.** — High factor autocorrelation was penalized by poor recency metrics; this change improves signal sensitivity to short-term residual return anomalies without incurring excessive turnover.
2. **Introduced a cross-sectional macro lead-lag interaction with USDRUB.** — Diversifies the alpha source to reduce reliance on residual momentum by conditioning the signal on the relationship between price returns and FX regime shifts.

