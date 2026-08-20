# Factor `8f1a51af` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`aba60e09`; explore=`2656bd7b`; inspirations=`d5fe04cf`, `d7fb19ef`

## Why this mutation
The previous high-churn microstructure signal was ineffective; I am replacing it with a robust macro-conditioned mechanism that incorporates USDRUB sensitivity and trend-based ranking. This shift addresses the high turnover and instability by anchoring the signal in structural market data rather than volatile intraday noise.

## Insights used
- mechanism_expansion][beneficial][high]: Introduce a macro-conditioned tilt by checking the correlation of recent returns with USDRUB or Brent.
- strategy_mutation][harmful][high]: The signal information horizon is too short (ic_decay_horizon_raw=1.0).
- strategy_mutation][harmful][high]: The turnover regularizer (0.194) is penalizing the strategy heavily. Move away from 15-bar microstructure signals.

## Concrete changes from the parent
1. **Introduced macro-conditioned alpha tilt using USDRUB returns as a structural covariate.** — By incorporating USDRUB return correlation, the model captures regime-specific alpha, which provides a more stable and structurally grounded signal than pure microstructure noise.
2. **Increased temporal smoothing (DECAYLINEAR) from 15 to 120 bars.** — This significantly reduces signal churn and lowers turnover costs, directly addressing the excessive turnover regularizer penalty observed in previous generations.
3. **Replaced high-frequency shadow pressure with a 60-day trend anchor for ranking.** — Using a longer-term trend anchor stabilizes the cross-sectional ranking across regimes, preventing the factor from reacting to ephemeral intraday volatility.

