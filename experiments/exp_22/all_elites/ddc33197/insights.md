# Factor `ddc33197` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bad8bbe5`; explore=`83209f0f`; inspirations=`afd52c02`, `ee333943`

## Why this mutation
This mutation targets excessive signal turnover by replacing linear composite weights with a rank-based ensemble and smoothing the trend component using a longer 120-day EMA. It also introduces a distance-from-high metric to capture exhaustion and incorporates dividend yield to reduce correlation with canonical momentum style, aiming to improve both the RankICIR and the library weight.

## Insights used
- The signal turnover (82.5) is high, incurring a 0.206 fitness penalty. The raw signal composite is too sensitive; replace the linear weighting with a rank-based ensemble to dampen noise and lower turnover.
- Increase the EMA window for trend_signal from 60 to 120 to improve signal-to-noise.
- Incorporate dividend-yield or seasonal calendar anomalies to reduce correlation with the canonical momentum style and gain library weight.

## Concrete changes from the parent
1. **Replaced linear signal weights with a rank-ensemble to dampen sensitivity and turnover.** — Linear combinations of factors often amplify noise components; cross-sectionally ranking the components before blending keeps the contribution bounded and improves signal stability.
2. **Lengthened momentum trend window from 60 to 120 bars and added distance-to-high (c/TS_MAX(c, 252)) as an exhaustion proxy.** — Increasing the trend window reduces signal 'flicker' in volatile market regimes, while the exhaustion proxy adds a mean-reverting dimension to the momentum signal.
3. **Incorporated dividend yield (div_yield) as a style-diversification component.** — Dividend yield is orthogonal to pure price momentum; adding it reduces style correlation and helps the signal avoid crowding in momentum-heavy library portfolios.

