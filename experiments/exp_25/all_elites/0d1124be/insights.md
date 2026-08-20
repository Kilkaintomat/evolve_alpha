# Factor `0d1124be` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28608178`; explore=`14f190f5`; inspirations=`96d1b1f2`, `e2d4d08a`

## Why this mutation
The factor utilizes macro-conditioned tilts to reduce style correlation while addressing the harmful inertia of the previous signal. By replacing the static VWAP pressure with a macro-trend-adjusted microstructure component and shortening the decay window, we anticipate improved responsiveness and lower turnover.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Incorporated macro-regime conditioning by multiplying microstructure signals with the trailing 60-day trend of USDRUB.** — This anchors signal weights to exogenous FX risk, which is a major factor in MOEX performance and diversifies the factor away from saturated style anchors.
2. **Reduced DECAYLINEAR smoothing window from 30 to 10 bars.** — High autocorrelation and inertia were identified as primary impediments to alpha capture; a shorter window increases signal agility.
3. **Replaced the VWAP pressure component with a volatility-normalized microstructure exhaustion metric.** — Using volatility-scaling ensures the signal remains robust across different market cycles, preventing high-volatility regimes from overwhelming the rank.

