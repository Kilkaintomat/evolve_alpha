# Factor `8a857001` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dd73593c`; explore=`754d448c`; inspirations=`9b2cbdbe`, `ce4d1e5a`

## Why this mutation
The mutation combines the stable microstructure signal of Parent 1 with macro-contextual adjustments and aggressive turnover reduction. By increasing smoothing to 120 days and introducing a USDRUB-correlation tilt, we address the harmful high turnover while diversifying the signal away from the style-max-corr cluster.

## Insights used
- High turnover (48.4) compared to target (<10) is penalizing fitness. Current DECAYLINEAR(60) is insufficient. Increase smoothing window to 120+ to reduce churn and improve rank autocorrelation.
- Introduce a macro-conditioned tilt using IS_CORR(..., usdrub, 60) to adjust the alpha based on currency risk, as current signals lack macro context.
- The gap definition (o/c_prev - 1) is a standard momentum-style proxy. Replace with a volatility-adjusted overnight gap: gap / TS_STD(gap, 20) to focus on abnormal overnight moves.

## Concrete changes from the parent
1. **Increased signal persistence by doubling the decay window from 60 to 120 bars.** — This directly targets the high signal turnover and rank autocorrelation, aligning the factor with the <10x target and reducing regularizer costs.
2. **Integrated a macro-tilt using USDRUB correlation and replaced the standard gap with a volatility-normalized version.** — The USDRUB correlation adds a structural dimension independent of microstructure; normalizing the overnight gap by 20-day volatility prevents high-volatility noise from dominating the signal.

