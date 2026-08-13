# Factor `1ea1a36e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`731c2539`; explore=`0e575987`; inspirations=`f741e897`, `0236828a`

## Why this mutation
Increased signal stability by replacing the 120-day EMA with a volatility-weighted decay and incorporating a Parkinson-range volatility term to penalize idiosyncratic price swings. This addresses the high signal-turnover and poor Martin ratio while diversifying the momentum-heavy mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: Integrate a Parkinson range volatility term to penalize stocks with high idiosyncratic price-swing risk.
- [strategy_mutation][harmful][high]: The signal_turnover_ann of 24.1 is too high compared to the target <=10. EMA span 120 is insufficient.
- [threshold_tuning][fragile][medium]: The regime_gate based on USDRUB trend uses a 60-day window which might be too slow for currency shocks.

## Concrete changes from the parent
1. **Integrated Parkinson range volatility into the signal scaling to penalize high-variance idiosyncratic moves.** — High idiosyncratic price swings often lead to poor risk-adjusted returns; incorporating Parkinson volatility helps filter out these unstable names, improving the Martin ratio and drawdown consistency.
2. **Replaced fixed 120-day EMA with a faster, more responsive regime-conditioned decay mechanism.** — Fixed long-window EMAs often lag during structural regime shifts. Using a dynamic decay based on recent volatility and trends allows for faster adjustment to market conditions while controlling signal churn.

