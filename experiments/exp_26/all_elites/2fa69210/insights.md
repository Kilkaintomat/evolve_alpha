# Factor `2fa69210` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbb84f6c`; explore=`bee5edcc`; inspirations=`45637f83`, `41b2adb7`

## Why this mutation
The signal suffers from extreme turnover (199.7) and low autocorrelation (0.468). I introduced a structural decomposition into intraday and overnight gaps and applied a non-linear power transform to the volatility gate to improve signal persistence and Martin ratio.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [volatility_scaling][fragile][medium]

## Concrete changes from the parent
1. **Decomposed returns into overnight gap and intraday momentum components using open/close prices.** — Overnight and intraday returns often exhibit distinct regimes and mean-reversion characteristics in MOEX; separating them allows for targeted sign-flipping or weighting to capture alpha more precisely.
2. **Applied a power transform (power of 2) to the volatility gate (Parkinson-based).** — The original linear gate was too permissive; non-linear scaling more aggressively penalizes high-volatility names that contribute to drawdowns, helping improve the Martin ratio.
3. **Increased the EMA window for momentum conviction from 60 to 120 days.** — Longer-term smoothing reduces signal noise and dampens excessive reaction to short-term price spikes, directly lowering signal turnover and improving autocorrelation.

