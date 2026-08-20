# Factor `d9e84b37` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`00063e26`; explore=`eea11bdf`; inspirations=`e37a0ef4`, `049c255c`

## Why this mutation
The previous mechanism was limited by high autocorrelation and fast signal turnover. By introducing a Parkinson-volatility-conditioned microstructure signal and shortening the smoothing decay, we effectively balance faster information capture with reduced churn, addressing both the high signal decay rate and turnover concerns identified in the lineage.

## Insights used
- The signal decay is too fast (ic_decay_horizon_raw=1.0) and autocorrelation is too high (0.985), indicating the 80-bar EMA is over-smoothing noise rather than capturing trend.
- The Parkinson volatility component (log(high/low)^2) is not cross-sectionally normalized before multiplication.
- Annual turnover (18.1) exceeds the 10x target for slow factors. Increase the decay parameter in the smoothing function or adjust the raw signal to reduce daily churn.

## Concrete changes from the parent
1. **Integrated Parkinson range volatility as a regime-conditioning feature, cross-sectionally ranked to stabilize the impact of idiosyncratic volatility.** — Parkinson volatility (log(high/low)^2) provides a robust measure of intraday price dispersion. By ranking it, we ensure that signals are not dominated by specific high-volatility names, improving cross-sectional stability.
2. **Replaced the rigid 80-bar EMA with a shorter 20-bar DECAYLINEAR smoothing mechanism to reduce lag and improve information horizon.** — Long-window EMA was identified as the cause of excessive signal decay and high rank autocorrelation. A 20-bar DECAYLINEAR filter captures faster microstructure dynamics and reduces signal churn regularizer penalties.

