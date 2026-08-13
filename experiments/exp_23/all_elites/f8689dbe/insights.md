# Factor `f8689dbe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed4f1acf`; explore=`710e4425`; inspirations=`f5630865`, `f45918e1`

## Why this mutation
This mutation targets the high style correlation with momentum by replacing the lead-lag component with a cross-sectional Amihud liquidity-beta signal, while refining the volatility normalization to better capture regime-switching risk. These changes diversify the alpha sources away from the momentum clone while maintaining signal smoothness via improved decay parameters.

## Insights used
- [strategy_mutation][harmful][high]: Style correlation (style_max_corr=0.915) is high, indicating the model is a momentum clone. Mutation should replace the 252-day momentum component with a non-momentum mechanism like macro-conditioned tilts or microstructure flow.
- [mechanism_innovation][beneficial][high]: The lead-lag component (lagged_beta * market return) is too close to index-beta factors. Introduce a lead-lag mechanism based on liquidity shocks, such as cross-sectional Amihud beta to market-wide turnover.
- [volatility_scaling][beneficial][medium]: The vol_regime divisor (TS_MEAN(parkinson, 20) / TS_MEAN(parkinson, 252)) is potentially noisy. Replace with a Parkinson range standard deviation to better capture volatility term structure and regime-switching risk.

## Concrete changes from the parent
1. **Replaced the lagged-beta lead-lag component with an Amihud liquidity-beta interaction.** — The original lead-lag mechanism was too correlated with general market beta. Using Amihud liquidity shocks (stock-level liquidity sensitivity to market turnover) introduces a microstructure-based anomaly that is structurally independent of pure momentum, lowering style correlation.
2. **Upgraded volatility regime divisor to a Parkinson range standard deviation.** — Replacing a simple mean ratio with a rolling standard deviation of the Parkinson range better captures the volatility term structure and transient regime shifts, improving the signal-to-noise ratio in volatile market phases.

