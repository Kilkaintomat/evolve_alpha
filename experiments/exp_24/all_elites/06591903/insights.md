# Factor `06591903` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3368fac7`; explore=`b530a4ad`; inspirations=`f0519a21`, `64c39f67`

## Why this mutation
The prior mechanism was overly reliant on a high-turnover mean-reversion signal with high autocorrelation, leading to inefficient turnover costs. I have integrated a more stable trend-following component (path quality relative to 252-day high) and replaced the brittle turnover-based filtering with a more robust liquidity-scaling mechanism, consistent with the successful patterns seen in recent lineage.

## Insights used
- The macro-conditioned mean reversion (fx_trend * reversal) has a negative RankIC (-0.0081). Replacing the USDRUB trend with an alternative macro series (e.g., Brent or RUONIA) could capture better regime-dependent alpha.
- Factor autocorrelation at 0.992 is extremely high, driving signal turnover to 21.6. Reduce the 90-day EMA smoothing window to 30-40 to allow the signal to adapt faster to recent regime shifts.
- Mechanism uses ret.rolling(20).mean() for reversal, which is saturated. Introduce microstructure-based signals like Corwin-Schultz spread (high/low ratio) to exploit liquidity anomalies instead of pure momentum-based reversal.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread proxy (log high/low ratio squared, 60-day mean) to capture liquidity-based anomalies.** — Moving away from pure return-based reversal to microstructure signals directly addresses the saturation of mean-reversion signals and introduces a more robust alpha source less likely to decay as rapidly.
2. **Replaced USDRUB trend-following with a 252-day distance-to-high path-quality metric combined with a momentum-regime filter.** — Simplifying the macro-conditioning reduces style-correlation with the broader momentum pool while capturing long-term structural trends, improving the beta-residual performance.
3. **Reduced EMA smoothing window from 90 to 40 days to improve signal responsiveness to recent regime shifts.** — High autocorrelation (0.992) indicated an over-smoothed signal that lags behind fast market reversals; a shorter window facilitates better recency-weighted RankICIR.

