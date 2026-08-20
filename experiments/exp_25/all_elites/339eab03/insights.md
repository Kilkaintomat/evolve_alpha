# Factor `339eab03` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5057e72c`; explore=`a1b6756c`; inspirations=`975c4f25`, `ec3b8894`

## Why this mutation
The current signal suffers from high turnover and noise resulting from short-window volatility metrics. By increasing the smoothing window for the Parkinson volatility and Amihud proxy, and incorporating a trend-based macro-filter to adapt to market regimes, we stabilize the liquidity premium signal and improve its long-term consistency.

## Insights used
- [threshold_tuning][rigid][medium]: The 20-bar window for vol_smooth is likely too short, causing high noise. Increase window size for Parkinson volatility and amihud_proxy to improve signal stability.
- [policy_bias][fragile][medium]: The signal currently ignores the market regime. Multiply the micro_signal by the sign of the recent 252-bar market trend to adapt to macro conditions.
- [strategy_mutation][beneficial][high]: Factor signal is too volatile (autocorr 0.575 / turnover 178.9). Introduce decay or increase smoothing windows on amihud_proxy to reduce churn and turnover costs.

## Concrete changes from the parent
1. **Increased the smoothing window for microstructure volatility proxies to reduce signal churn; extended Parkinson and Amihud windows from 20 to 60 bars.** — Short windows capture transient noise that leads to high turnover and costs. Extending these windows favors structural liquidity anomalies over daily fluctuations, directly addressing the high turnover and low RankIC observed in the current version.
2. **Integrated a 252-bar market trend filter to condition the liquidity premium signal.** — Liquidity-based anomalies often reverse or amplify depending on the broader market regime. Scaling the factor by the sign of the trailing market trend aligns the signal with macro-context, improving robustness against regime-specific drawdowns.

