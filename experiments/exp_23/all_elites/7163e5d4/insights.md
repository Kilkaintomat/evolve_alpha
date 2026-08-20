# Factor `7163e5d4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5f69cdb7`; explore=`e3cb5a34`; inspirations=`391cc1b6`, `53866803`

## Why this mutation
The parent factor exhibits high style correlation and excessive stability (autocorr ~0.999), hindering its ability to react to new regimes. I introduced a macro-regime filter using USDRUB trends and reduced smoothing to increase responsiveness, aiming to improve RankIC and diversify away from pure momentum.

## Insights used
- Factor is overly stable (autocorr 0.999), causing low decay (40 bars). Reduce smoothing window in DECAYLINEAR below 30 or introduce a faster, high-frequency component to boost RankIC.
- Style correlation (0.641) links the factor too closely to known momentum. Incorporate a macro-regime filter using USDRUB or brent trends to differentiate the signal from pure momentum.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 30 bars to 15 bars.** — The original window was too long for an adaptive signal, causing the observed high autocorrelation. A shorter window allows the ranking to reflect current market conditions faster, increasing RankIC.
2. **Integrated a macro-regime filter using a 20-day USDRUB delta.** — By multiplying the signal by the USDRUB 20-day trend, we introduce sensitivity to FX-driven market shocks, which differentiates the factor from plain momentum and potentially reduces style correlation.

