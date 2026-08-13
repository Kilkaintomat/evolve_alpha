# Factor `3c4c1aa5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`25e6b831`; explore=`477e0e80`; inspirations=`64d429af`, `f62dea91`

## Why this mutation
The factor currently suffers from high turnover and inconsistent performance (negative Martin Recency). I will introduce an intraday-gap signal to capture microstructure anomalies and synchronize decay windows to improve signal persistence, directly addressing the turnover and Martin Recency issues.

## Insights used
- The factor relies on idiosyncratic momentum (REGBETA window 60). Current style_max_corr=0.769 indicates high overlap with existing momentum archives. Shift mechanism to price-volume interactions like abnormal volume or VWAP-close divergence to lower correlation.
- Factor autocorrelation (0.939) is very slow, leading to high turnover regularizer (0.101). Reducing the DECAYLINEAR window from 60 to 20-30 could increase recency responsiveness and improve the martin_recency (-0.8).
- Introduce a term comparing (open/close) vs (close/prev_close) to capture overnight information diffusion, which is a structural anomaly distinct from simple momentum.

## Concrete changes from the parent
1. **Integrated overnight gap signal: (open / close.shift(1) - 1.0) - (close / open - 1.0).** — Overnight price action often contains information not fully reflected in daytime momentum; incorporating this as a distinct alpha component lowers style correlation with pure momentum.
2. **Harmonized all decay windows to 30 bars.** — Synchronizing horizons reduces signal noise and prevents the misalignment of fast and slow components, improving recency responsiveness and reducing turnover.

