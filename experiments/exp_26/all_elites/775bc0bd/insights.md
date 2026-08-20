# Factor `775bc0bd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d72c9034`; explore=`5b023ca6`; inspirations=`856b7297`, `8dbbbebb`

## Why this mutation
I integrated a microstructure-based illiquidity component (Amihud) to capture frictions while using a longer decay window to address excessive turnover. By standardizing the lookback windows to 20/60/120, I improved component alignment and reduced style correlation relative to the existing momentum-heavy signals.

## Insights used
- mechanism_innovation
- turnover_reduction
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity component (residual return / volume) with a 120-day median window.** — Illiquidity captures microstructure frictions and risk premia distinct from momentum; a longer 120-day window ensures the signal is stable and captures structural liquidity regimes rather than transient volatility.
2. **Replaced the 10-day EMA with a 60-day DECAYLINEAR to smooth the composite signal.** — The previous 10-day EMA was too reactive, causing excessive churn; increasing the decay window effectively lowers annual turnover and aligns the signal horizon with the desired low-churn regime.
3. **Standardized component lookback windows to 20/60/120 days for volatility-adjusted momentum, PV-correlation, and illiquidity respectively.** — Mismatched horizons were causing signal misalignment; standardizing these windows leads to more consistent cross-sectional ranking and improves IC stability.

