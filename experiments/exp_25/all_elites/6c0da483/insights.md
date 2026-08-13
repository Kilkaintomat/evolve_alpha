# Factor `6c0da483` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`174630f9`; explore=`8f448826`; inspirations=`8a49ffde`, `4f4f2a0d`

## Why this mutation
The mutation replaces a high-turnover, low-predictive-power reversal signal with a robust microstructure-based liquidity mechanism. By integrating Parkinson Range volatility (microstructure friction) and conditioning it on smoothed abnormal volume (liquidity-beta), the factor targets persistent anomalies while reducing turnover via long-horizon smoothing.

## Insights used
- [mechanism_selection][harmful][high]
- [turnover_optimization][rigid][medium]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Implemented a microstructure-based alpha factor utilizing Parkinson Range volatility calibrated against liquidity.** — Microstructure-based signals (e.g., bid-ask spread proxies or volatility ranges) often capture persistent transaction-cost incentives better than raw price trends. Parkinson Range provides an efficient measure of intraday volatility that doesn't suffer from overnight gaps, and smoothing it by liquidity ensures the signal is populated only in high-conviction regimes.
2. **Increased signal persistence using a 60-day EMA decay window.** — The previous signal had a decay horizon of 2.2 bars, leading to noise-dominated trading. By lengthening the smoothing window, we increase the rank autocorrelation, satisfying the turnover regularizer and ensuring the signal survives the execution lag.

