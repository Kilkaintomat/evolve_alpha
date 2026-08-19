# Factor `958ea781` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`769bd7b3`; explore=`0ab675f1`; inspirations=`82579af3`, `f409f5c4`

## Why this mutation
The previous signals suffered from extreme turnover and low signal-to-noise ratios. By implementing a macro-conditioned liquidity factor (Amihud-based) and filtering by long-term price-volume trends, we shift from transient microstructure noise to persistent structural anomalies, significantly reducing turnover and improving signal stability.

## Insights used
- The current factor uses cumsum of demeaned prices which introduces extreme path dependency and noise, resulting in poor RankIC (-0.0006). Replace this cumulative logic with short-term price-volume interplay mechanisms.
- The factor has an extremely high signal turnover (342.5) and factor_autocorr_raw (0.991), indicating excessive churn. Shift towards slower, more persistent signals to reduce the turnover regularizer and stabilize the IC.
- Introduce a macro-conditioned tilt using USDRUB or Brent trends to provide structural alpha that persists across different market regimes, rather than relying on price-volume correlations that fluctuate rapidly.

## Concrete changes from the parent
1. **Implemented a liquidity-based anomaly using the Amihud ratio (abs return divided by value) smoothed over 60 bars.** — Amihud's measure is a standard, robust proxy for price impact per unit of volume, providing a structural signal that persists longer than pure price momentum.
2. **Incorporated a macro-regime interaction by scaling the liquidity signal with the 60-day trend of USDRUB.** — Conditioning stock-specific liquidity signals on macro-currency trends allows the model to adapt to different market regimes, reducing reliance on idiosyncratic noise.

