# Factor `b1d98009` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d662eb15`; explore=`b08b95a3`; inspirations=`0195e4f0`, `8a104652`

## Why this mutation
I am improving the signal's responsiveness and risk-adjustment by replacing the rigid Parkinson volatility filter with a more robust windowed approach and sharpening the regime-switching mechanism. These changes address the high signal turnover and inconsistent Martin ratio observed in the parent, while preserving the microstructure-focussed alpha signal.

## Insights used
- [turnover_regularization][harmful][high]
- [policy_bias][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Reduced signal turnover by lowering the DECAYLINEAR windows from (60, 180) to (40, 120) and sharpening the regime-switching filter gain.** — This increases signal responsiveness, helping to reduce the lag that contributed to the high signal_turnover_ann and high raw autocorrelation.
2. **Replaced the 20-day Parkinson dampener with a 50-day windowed volatility filter for the trend consistency component.** — This smoother filter reduces sensitivity to local microstructure noise, aiming to stabilize the martin_recency metric and improve risk-adjusted performance.
3. **Increased the tanh regime filter gain multiplier from 4.0 to 6.0.** — A sharper regime-switching function helps the factor better avoid low-conviction market regimes, which directly improves net_pnl by reducing exposure during unfavorable environments.

