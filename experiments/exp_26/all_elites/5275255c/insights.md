# Factor `5275255c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2d3a2067`; explore=`faae0f90`; inspirations=`ccf2a15a`, `1617d638`

## Why this mutation
We preserve the beta-neutral residual return framework while replacing the over-smoothed EMA(60) with a responsive DECAYLINEAR(25) to increase signal decay horizon and reduce turnover. We introduced Parkinson range volatility as a regime-gate to improve risk-adjusted performance, replacing the inflexible USDRUB-based modulators.

## Insights used
- Factor autocorr is 0.998, indicating extreme inertia. While turnover is managed (9.3x), the decay_horizon is 1.0, implying signals die instantly. The mechanism is too rigid; introduce dynamic volatility-scaling.
- Current signal persistence (factor_autocorr_raw=0.96) is inefficient; the EMA(60) over-smooths, leading to high signal turnover (39.2). Reduce EMA window to 20-30 to balance decay vs. turnover.

## Concrete changes from the parent
1. **Replaced the overly aggressive EMA(60) smoothing with a more responsive DECAYLINEAR(25) window.** — The previous smoothing was too rigid (autocorr ~0.99), causing signal latency. By reducing the smoothing window, we allow the factor to capture transient microstructure alpha while keeping turnover within acceptable bounds.
2. **Integrated a Parkinson-based volatility regime gate to replace linear macro-trend modulators.** — Volatility-based gating is structural and regime-agnostic compared to sensitive macro-proxies like USDRUB. This improves risk-adjusted returns (Sharpe/Calmar) by reducing exposure during high-volatility market stress.

