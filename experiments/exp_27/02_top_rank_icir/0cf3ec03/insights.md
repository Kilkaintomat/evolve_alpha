# Factor `0cf3ec03` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`60ec458c`; explore=`5fc6066c`; inspirations=`def4d358`, `8db5df81`

## Why this mutation
I addressed the high signal turnover bottleneck by replacing short-window decay logic with longer-term 60-bar windows and introduced a regime-conditioned switch using the sign of FX trends rather than direct multiplication. This hybrid approach preserves the effective market-residualization mechanism while improving signal stability and reducing turnover costs.

## Insights used
- strategy_mutation: High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- mechanism_design: The FX trend interaction (residual_alpha * fx_trend) is noisy. Replace with a regime-conditioned switch using SIGN(fx_trend) to amplify signal directionality only when FX momentum is strong.
- turnover_regularization: Factor autocorr (0.444) indicates high frequency volatility. Introduce a 5-day EMA over the final combined signal to reduce churn and align with the 3bp trading cost structure.

## Concrete changes from the parent
1. **Increased the smoothing window for price-volume anomaly detection by shifting from 20-bar to 60-bar DECAYLINEAR windows.** — Short windows contribute to excessive churning in liquid assets. Expanding the window reduces signal noise and lowers annual turnover, directly addressing the turnover regularizer penalty.
2. **Replaced direct multiplicative interaction between macro trends and alpha with a directional signal switch using the SIGN function.** — Direct multiplication by noisy trend signals often amplifies noise during regime transitions. Using the SIGN function acts as a binary regime filter that preserves the sign of the alpha only when the macro condition is active.
3. **Introduced a 5-day EMA post-processing layer on the final composite factor.** — This acts as a low-pass filter to dampen intraday or short-term volatility in the cross-sectional ranking, improving the stability of the signal for the constrained long-short book.

