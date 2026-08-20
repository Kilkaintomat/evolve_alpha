# Factor `9fa85c34` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fdd691d9`; explore=`7d3c4c32`; inspirations=`342dcb53`, `1a05e225`

## Why this mutation
The existing factor suffers from excessive signal turnover and high style correlation caused by generic VWAP divergence and redundant beta-neutralization. I am replacing these with a macro-conditioned lead-lag mechanism and significantly increasing smoothing to improve the information horizon, effectively addressing the style crowding and turnover regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: The factor has high signal turnover (79.3) and high correlation to style (0.878). The beta-neutral book (B2) performs poorly (-0.2743). Shift mechanism toward macro-conditioned tilts to reduce style crowding.
- [parameter_tuning][beneficial][medium]: Factor autocorrelation (0.881) is near the 0.9 threshold. Increasing the DECAYLINEAR smoothing window from 60 to 120-180 bars will lower turnover and improve the turnover regularizer penalty.
- [strategy_mutation][harmful][high]: Residual neutralisation using REGBETA(ret, mkt, 252) minus (beta.shift(1) * mkt) is already accounted for in fitness target. This creates a double-subtraction issue. Remove manual neutralization for cleaner alpha.

## Concrete changes from the parent
1. **Replaced short-term price-volume correlations with a macro-conditioned lead-lag signal by correlating returns with lagged USDRUB changes.** — This targets macro risk exposure directly, reducing the high style correlation reported in recent metrics while moving away from the crowded intraday reversal space.
2. **Increased the smoothing window for the primary signal from 60 to 180 bars using DECAYLINEAR.** — This forces the factor into a lower-turnover regime, which should lower the turnover regularizer penalty and improve the overall fitness metric based on recent sensitivity analysis.
3. **Removed manual market-beta neutralization.** — Since the fitness harness evaluates performance against beta-residual returns, manual removal was redundant and likely introduced noise/instability; removal simplifies the signal.

