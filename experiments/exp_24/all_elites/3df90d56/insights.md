# Factor `3df90d56` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b74ae34d`; explore=`5bcf9b99`; inspirations=`e64dbcc5`, `f447400e`

## Why this mutation
I balanced proven components (beta-neutralized idiosyncratic return, trend persistence) with targeted improvements like reducing signal turnover through shorter smoothing windows and introducing overnight/intraday information diffusion via gap dynamics. By standardizing lookbacks to 60 days and incorporating volume-weighted momentum, I aligned the signal's information horizon with the market's recent regime.

## Insights used
- Signal turnover (34.7) is high, significantly reducing fitness (turnover_reg 0.087).
- Current mechanism relies heavily on price/volume trends. Introduce overnight/intraday gaps
- Standardize lookbacks to 60 days where possible to align information horizons across components.

## Concrete changes from the parent
1. **Reduced signal smoothing window from 252 days to 90 days via DECAYLINEAR to improve reactivity and reduce turnover.** — High turnover penalized the fitness too heavily in previous iterations; a 90-day window provides a better balance between signal inertia and responsiveness.
2. **Incorporated an overnight gap feature: log(open / close.shift(1)) * log(vol / vol.rolling(60).mean() + 1e-9).** — Capturing overnight return gaps conditioned by abnormal trading volume exploits delayed information diffusion, adding a new source of structural alpha.
3. **Standardized all lookback windows (beta estimation, trend consistency, and volume-weighted momentum) to 60 days.** — Aligning information horizons prevents competing signals from drifting out of phase, simplifying the signal construction and potentially improving rank consistency.

