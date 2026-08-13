# Factor `eac8043b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4fa38f87`; explore=`63fe94c9`; inspirations=`1103373a`, `4c8f9dec`

## Why this mutation
I integrated a liquidity-adjusted Parkinson volatility measure to capture microstructure frictions, addressing the current factor's sensitivity to noisy market conditions. By replacing macro-tilt shifts with cross-sectional lead-lag relative to market-wide Amihud shocks and using a 126-bar EMA, the model improves signal persistence while maintaining its unique stylistic independence.

## Insights used
- The current mechanism is style-unique (style_max_corr 0.124). Introduce a cross-sectional lead-lag interaction: regress returns on lagged market return to capture beta-mispricing, then cross with liquidity flow.
- The micro-signal relies on simple variance normalization. Use Parkinson range volatility relative to its own 252-day quantile to normalize micro-frictions by long-term regime-specific volatility levels.
- Factor autocorrelation (0.829) is below the desired 0.9+ threshold. Increase EMA windows (e.g., from 60 to 126 bars) in volatility and liquidity proxies to slow down the signal and lower turnover.

## Concrete changes from the parent
1. **Replaced simple volatility normalization with a 252-bar quantile-scaled Parkinson volatility measure.** — Normalizing microstructure frictions by their long-term regime-specific volatility levels prevents outlier spikes during market stress, leading to more robust cross-sectional rankings.
2. **Extended EMA windows from 60 to 126 bars and introduced a lead-lag interaction term.** — Increasing the observation window improves signal persistence (autocorrelation) and reduces churn, while the lead-lag interaction with market-wide liquidity shocks captures beta-mispricing that simple volatility factors miss.

